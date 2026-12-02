import argparse
import re
from dataclasses import asdict, replace
from pathlib import Path

from app.agents.base import AgentConfig

from app.experiments.runner import (
    Competitor,
    run_experiment,
)

from app.experiments.scenarios import (
    ExperimentCase,
    validate_readiness,
)

from app.experiments.official_runner import (
    now,
    environment,
    write_json,
    write_summary,
    summary_rows,
    validate_result,
)


def build_extension_plan():
    baseline_config = AgentConfig(
        iterations=300,
        c=1.4,
        rollout='random',
    )

    baseline = Competitor(
        algorithm='mcts',
        config=baseline_config,
    )

    improved = Competitor(
        algorithm='mcts',
        config=replace(
            baseline_config,
            rollout='heuristic',
        ),
    )

    minimax = Competitor(
        algorithm='minimax',
        config=AgentConfig(
            depth=2,
            candidate_limit=10,
            pruning=True,
        ),
    )

    return (
        ExperimentCase(
            id='baseline_vs_heuristic',
            label='MCTS Random vs MCTS Heuristic',
            competitor_a=baseline,
            competitor_b=improved,
        ),

        ExperimentCase(
            id='baseline_vs_minimax',
            label='MCTS Random vs MiniMax AB',
            competitor_a=baseline,
            competitor_b=minimax,
        ),

        ExperimentCase(
            id='heuristic_vs_minimax',
            label='MCTS Heuristic vs MiniMax AB',
            competitor_a=improved,
            competitor_b=minimax,
        ),
    )


def execute(
    pairs: int,
    seed: int,
    source_revision: str,
    output: Path,
    smoke: bool = False,
):
    if not 10 <= pairs <= 30:
        raise ValueError(
            'Extension requires 10-30 pairs'
        )

    if not 0 <= seed <= 9007199254740991:
        raise ValueError('Invalid seed')

    if not re.fullmatch(
        r'[0-9a-fA-F]{40}',
        source_revision,
    ):
        raise ValueError(
            'source_revision must be a full Git SHA'
        )

    cases = build_extension_plan()

    if smoke:
        cases = cases[:1]

    actual_pairs = 1 if smoke else pairs

    validate_readiness(cases)

    output.mkdir(
        parents=True,
        exist_ok=False,
    )

    manifest_path = output / 'manifest.json'

    manifest = {
        'status': 'running',
        'scenario': 'mcts_extension',
        'mode': 'smoke' if smoke else 'official',

        'methodology': (
            'Combined heuristic expansion and rollout '
            'compared with random baseline'
        ),

        'source_revision': source_revision,
        'environment': environment(),

        'started_at': now(),
        'finished_at': None,

        'seed': seed,
        'pairs_per_case': actual_pairs,

        'total_cases': len(cases),
        'total_games': len(cases) * actual_pairs * 2,

        'completed_cases': [],
        'error': None,

        'plan': [
            asdict(case)
            for case in cases
        ],
    }

    write_json(
        manifest_path,
        manifest,
    )

    rows = []

    try:
        for index, case in enumerate(
            cases,
            start=1,
        ):
            print(
                f'[{index}/{len(cases)}] {case.label}',
                flush=True,
            )

            started_at = now()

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

            filename = f'{case.id}.json'

            write_json(
                output / filename,
                {
                    'case_id': case.id,
                    'case_label': case.label,

                    'source_revision': source_revision,

                    'started_at': started_at,
                    'finished_at': now(),

                    'result': asdict(result),
                },
            )

            rows.extend(
                summary_rows(
                    'mcts_extension',
                    case,
                    result,
                    source_revision,
                )
            )

            write_summary(
                output / 'summary.csv',
                rows,
            )

            manifest['completed_cases'].append({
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
        description='MCTS extension experiments',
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
    )

    args = parser.parse_args()

    execute(
        pairs=args.pairs,
        seed=args.seed,
        source_revision=args.source_revision,
        output=args.output,
        smoke=args.smoke,
    )


if __name__ == '__main__':
    main()