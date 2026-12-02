import argparse
import re

from dataclasses import asdict
from pathlib import Path

from app.agents.base import AgentConfig
from app.agents.registry import AGENTS

from app.agents.mcts.tactical_agent import (
    TacticalMCTSAgent,
)

from app.agents.mcts.policy_agent import (
    FastRolloutMCTSAgent,
    CombinedMCTSAgent,
)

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


def build_plan(
    iterations,
    variant,
    include_controls,
):
    random_config = AgentConfig(
        iterations=iterations,
        c=1.4,
        rollout='random',
    )

    heuristic_config = AgentConfig(
        iterations=iterations,
        c=1.4,
        rollout='heuristic',
    )

    minimax = Competitor(
        algorithm='minimax',

        config=AgentConfig(
            depth=2,
            candidate_limit=10,
            pruning=True,
        ),
    )

    variants = {
        'v1_random': Competitor(
            'mcts',
            random_config,
        ),

        'v2_expansion': Competitor(
            'mcts_tactical',
            random_config,
        ),

        'v3_rollout': Competitor(
            'mcts_fast_rollout',
            heuristic_config,
        ),

        'v3_combined': Competitor(
            'mcts_combined',
            heuristic_config,
        ),
    }

    selected = []

    if include_controls:
        selected.extend([
            'v1_random',
            'v2_expansion',
        ])

    if variant in ('all', 'rollout'):
        selected.append('v3_rollout')

    if variant in ('all', 'combined'):
        selected.append('v3_combined')

    return tuple(
        ExperimentCase(
            id=name,

            label=f'MiniMax vs {name}',

            competitor_a=minimax,

            competitor_b=variants[name],
        )

        for name in selected
    )


def execute(args):
    cases = build_plan(
        args.iterations,
        args.variant,
        args.include_controls,
    )

    temporary_agents = {
        'mcts_tactical': (
            TacticalMCTSAgent,
            True,
        ),

        'mcts_fast_rollout': (
            FastRolloutMCTSAgent,
            True,
        ),

        'mcts_combined': (
            CombinedMCTSAgent,
            True,
        ),
    }

    previous = {
        key: AGENTS.get(key)

        for key in temporary_agents
    }

    args.output.mkdir(
        parents=True,
        exist_ok=False,
    )

    manifest_path = (
        args.output / 'manifest.json'
    )

    manifest = {
        'status': 'running',

        'source_revision':
            args.source_revision,

        'environment': environment(),

        'started_at': now(),
        'finished_at': None,

        'pairs': args.pairs,
        'seed': args.seed,

        'iterations': args.iterations,
        'c': 1.4,

        'total_cases': len(cases),

        'total_games':
            len(cases) * args.pairs * 2,

        'plan': [
            asdict(case)

            for case in cases
        ],

        'completed_cases': [],
        'error': None,
    }

    write_json(
        manifest_path,
        manifest,
    )

    rows = []

    AGENTS.update(temporary_agents)

    try:
        validate_readiness(cases)

        for index, case in enumerate(
            cases,
            start=1,
        ):
            print(
                f'[{index}/{len(cases)}] '
                f'{case.label}',

                flush=True,
            )

            started_at = now()

            def progress(completed, total):
                print(
                    f'Games: {completed}/{total}',

                    flush=True,
                )

            result = run_experiment(
                competitor_a=case.competitor_a,

                competitor_b=case.competitor_b,

                pairs=args.pairs,

                seed=args.seed,

                on_progress=progress,
            )

            validate_result(
                result,
                args.pairs,
            )

            filename = f'{case.id}.json'

            write_json(
                args.output / filename,

                {
                    'case_id': case.id,

                    'source_revision':
                        args.source_revision,

                    'started_at': started_at,

                    'finished_at': now(),

                    'result': asdict(result),
                },
            )

            rows.extend(
                summary_rows(
                    'mcts_ablation',

                    case,

                    result,

                    args.source_revision,
                )
            )

            write_summary(
                args.output / 'summary.csv',
                rows,
            )

            summary = asdict(
                result.summary_b
            )

            manifest['completed_cases'].append({
                'case_id': case.id,

                'file': filename,

                'mcts_summary': summary,

                'minimax_summary': asdict(
                    result.summary_a
                ),
            })

            write_json(
                manifest_path,
                manifest,
            )

            print(
                f"MCTS wins: {summary['wins']} | "
                f"draws: {summary['draws']} | "
                f"losses: {summary['losses']}",

                flush=True,
            )

            print(
                'Average MCTS time (ms):',

                summary['average_time_ms'],

                flush=True,
            )

    except (Exception, KeyboardInterrupt) as error:

        manifest['status'] = 'failed'

        manifest['error'] = (
            str(error)

            or type(error).__name__
        )

        raise

    else:
        manifest['status'] = 'completed'

    finally:
        for key, value in previous.items():
            if value is None:
                AGENTS.pop(key, None)

            else:
                AGENTS[key] = value

        manifest['finished_at'] = now()

        write_json(
            manifest_path,
            manifest,
        )


def main():
    parser = argparse.ArgumentParser(
        description='MCTS rollout ablation study',
    )

    parser.add_argument(
        '--pairs',
        type=int,
        default=10,
    )

    parser.add_argument(
        '--iterations',
        type=int,
        default=300,
    )

    parser.add_argument(
        '--seed',
        type=int,
        default=42,
    )

    parser.add_argument(
        '--variant',

        choices=(
            'all',
            'rollout',
            'combined',
        ),

        default='all',
    )

    parser.add_argument(
        '--include-controls',
        action='store_true',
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

    args = parser.parse_args()

    if not 1 <= args.pairs <= 30:
        parser.error('Invalid pairs')

    if not 1 <= args.iterations <= 10000:
        parser.error('Invalid iterations')

    if not 0 <= args.seed <= 9007199254740991:
        parser.error('Invalid seed')

    if not re.fullmatch(
        r'[0-9a-fA-F]{40}',
        args.source_revision,
    ):
        parser.error('Expected full Git SHA')

    execute(args)


if __name__ == '__main__':
    main()