import argparse
import csv
import json
import os
import platform
import re
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from app.experiments.runner import run_experiment
from app.experiments.scenarios import (
    build_scenarios,
    validate_readiness,
)
from app.schemas import ExperimentRequest


SCENARIOS = (
    'comparison',
    'uct_c',
    'iterations',
)


def now():
    return datetime.now(timezone.utc).isoformat()


def environment():
    return {
        'python_version': platform.python_version(),
        'operating_system': platform.platform(),
        'machine': platform.machine(),
        'processor': platform.processor() or None,
        'logical_cpu_count': os.cpu_count(),
        'execution_mode': 'sequential',
        'timing_method': 'perf_counter',
    }


def write_json(path, data):
    temporary = path.with_suffix(
        path.suffix + '.tmp'
    )

    temporary.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        ),
        encoding='utf-8',
    )

    temporary.replace(path)


def write_summary(path, rows):
    if not rows:
        return

    temporary = path.with_suffix(
        path.suffix + '.tmp'
    )

    with temporary.open(
        'w',
        encoding='utf-8-sig',
        newline='',
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0]),
        )

        writer.writeheader()
        writer.writerows(rows)

    temporary.replace(path)


def build_plan(scenario, pairs, seed, smoke=False):
    if not 10 <= pairs <= 30:
        raise ValueError(
            'Official experiments require 10-30 pairs'
        )

    if smoke:
        cases = build_scenarios(
            ExperimentRequest(
                scenario='comparison',
                pairs=pairs,
                seed=seed,
            )
        )

        return [
            ('comparison', case)
            for case in cases
            if case.id == 'minimax_vs_mcts'
        ]

    selected = (
        SCENARIOS
        if scenario == 'all'
        else (scenario,)
    )

    plan = []

    for name in selected:
        request = ExperimentRequest(
            scenario=name,
            pairs=pairs,
            seed=seed,
        )

        cases = build_scenarios(request)

        plan.extend(
            (name, case)
            for case in cases
        )

    return plan


def summary_rows(
    scenario,
    case,
    result,
    source_revision,
):
    rows = []

    for side in ('A', 'B'):
        competitor = (
            result.competitor_a
            if side == 'A'
            else result.competitor_b
        )

        summary = (
            result.summary_a
            if side == 'A'
            else result.summary_b
        )

        config = competitor.config

        is_minimax = (
            competitor.algorithm == 'minimax'
        )

        is_mcts = (
            competitor.algorithm == 'mcts'
        )

        rows.append({
            'source_revision': source_revision,
            'scenario': scenario,
            'case_id': case.id,
            'case_label': case.label,
            'side': side,
            'algorithm': competitor.algorithm,
            'pairs': result.pairs,
            'seed': result.seed,

            'depth': (
                config.depth
                if is_minimax else None
            ),

            'candidate_limit': (
                config.candidate_limit
                if is_minimax else None
            ),

            'pruning': (
                config.pruning
                if is_minimax else None
            ),

            'iterations': (
                config.iterations
                if is_mcts else None
            ),

            'uct_c': (
                config.c
                if is_mcts else None
            ),

            'rollout': (
                config.rollout
                if is_mcts else None
            ),

            **asdict(summary),
        })

    return rows


def validate_result(result, pairs):
    expected_games = pairs * 2

    if len(result.games) != expected_games:
        raise RuntimeError(
            'Unexpected number of games'
        )

    for side in ('A', 'B'):
        summary = (
            result.summary_a
            if side == 'A'
            else result.summary_b
        )

        if (
            summary.games != expected_games
            or summary.wins
            + summary.draws
            + summary.losses
            != expected_games
        ):
            raise RuntimeError(
                f'Invalid summary for side {side}'
            )

        first_player_count = sum(
            game.x_side == side
            for game in result.games
        )

        if first_player_count != pairs:
            raise RuntimeError(
                f'Unbalanced first player: {side}'
            )

    if (
        result.summary_a.wins
        != result.summary_b.losses

        or result.summary_b.wins
        != result.summary_a.losses

        or result.summary_a.draws
        != result.summary_b.draws
    ):
        raise RuntimeError(
            'Inconsistent side summaries'
        )

    total_logged_moves = sum(
        len(game.moves)
        for game in result.games
    )

    total_summary_moves = (
        result.summary_a.ai_moves
        + result.summary_b.ai_moves
    )

    if total_logged_moves != total_summary_moves:
        raise RuntimeError(
            'Inconsistent move counts'
        )


def execute(
    scenario,
    pairs,
    seed,
    source_revision,
    output,
    smoke=False,
):
    if not re.fullmatch(
        r'[0-9a-fA-F]{40}',
        source_revision,
    ):
        raise ValueError(
            'source_revision must be a full Git SHA'
        )

    plan = build_plan(
        scenario,
        pairs,
        seed,
        smoke,
    )

    validate_readiness(
        tuple(case for _, case in plan)
    )

    actual_pairs = 1 if smoke else pairs

    output.mkdir(
        parents=True,
        exist_ok=False,
    )

    manifest_path = output / 'manifest.json'
    summary_path = output / 'summary.csv'

    manifest = {
        'status': 'running',
        'mode': 'smoke' if smoke else 'official',
        'started_at': now(),
        'finished_at': None,
        'source_revision': source_revision,
        'environment': environment(),
        'seed': seed,
        'pairs_per_case': actual_pairs,
        'total_cases': len(plan),
        'total_games': len(plan) * actual_pairs * 2,
        'completed_cases': [],
        'error': None,
        'plan': [
            {
                'scenario': name,
                'case_id': case.id,
                'label': case.label,
                'competitor_a': asdict(case.competitor_a),
                'competitor_b': asdict(case.competitor_b),
            }
            for name, case in plan
        ],
    }

    write_json(manifest_path, manifest)

    rows = []

    try:
        for index, (name, case) in enumerate(
            plan,
            start=1,
        ):
            case_started = now()

            print(
                f'[{index}/{len(plan)}] '
                f'{name}: {case.label}',
                flush=True,
            )

            def progress(completed, total):
                print(
                    f'  Games: {completed}/{total}',
                    flush=True,
                )

            result = run_experiment(
                competitor_a=case.competitor_a,
                competitor_b=case.competitor_b,
                pairs=actual_pairs,
                seed=seed,
                on_progress=progress,
            )

            validate_result(
                result,
                actual_pairs,
            )

            filename = (
                f'{name}__{case.id}.json'
            )

            write_json(
                output / filename,
                {
                    'scenario': name,
                    'case_id': case.id,
                    'case_label': case.label,
                    'source_revision': source_revision,
                    'started_at': case_started,
                    'finished_at': now(),
                    'result': asdict(result),
                },
            )

            rows.extend(
                summary_rows(
                    name,
                    case,
                    result,
                    source_revision,
                )
            )

            write_summary(
                summary_path,
                rows,
            )

            manifest['completed_cases'].append({
                'scenario': name,
                'case_id': case.id,
                'games': len(result.games),
                'file': filename,
            })

            write_json(
                manifest_path,
                manifest,
            )

            print(
                f'  A: {result.summary_a.win_rate:.1f}%'
                f' | B: {result.summary_b.win_rate:.1f}%',
                flush=True,
            )

    except (Exception, KeyboardInterrupt) as error:
        manifest['status'] = 'failed'

        manifest['error'] = (
            str(error) or type(error).__name__
        )

        manifest['finished_at'] = now()

        write_json(
            manifest_path,
            manifest,
        )

        raise

    manifest['status'] = 'completed'
    manifest['finished_at'] = now()

    write_json(
        manifest_path,
        manifest,
    )

    print(
        f'Completed: {output}',
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(
        description='Official Caro AI experiments',
    )

    parser.add_argument(
        '--scenario',
        choices=('all', *SCENARIOS),
        default='all',
    )

    parser.add_argument(
        '--pairs',
        type=int,
        default=10,
    )

    parser.add_argument(
        '--seed',
        type=int,
        default=42,
    )

    parser.add_argument(
        '--source-revision',
        required=True,
    )

    parser.add_argument(
        '--output',
        type=Path,
        required=True,
    )

    parser.add_argument(
        '--smoke',
        action='store_true',
        help='Run a two-game integration smoke test',
    )

    args = parser.parse_args()

    if args.smoke and args.scenario != 'all':
        parser.error(
            '--smoke cannot be combined with a specific scenario'
        )

    execute(
        scenario=args.scenario,
        pairs=args.pairs,
        seed=args.seed,
        source_revision=args.source_revision,
        output=args.output,
        smoke=args.smoke,
    )


if __name__ == '__main__':
    main()
