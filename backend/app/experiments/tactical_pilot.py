import argparse
import re

from dataclasses import asdict

from pathlib import Path

from app.agents.base import AgentConfig

from app.agents.registry import AGENTS

from app.agents.mcts.tactical_agent import (
    TacticalMCTSAgent,
)

from app.experiments.runner import (
    Competitor,
    run_experiment,
)

from app.experiments.official_runner import (
    now,
    environment,
    write_json,
    validate_result,
)


def main():
    parser = argparse.ArgumentParser(
        description='Tactical MCTS pilot experiment',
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
        '--source-revision',
        required=True,
    )

    parser.add_argument(
        '--output',
        type=Path,
        required=True,
    )

    parser.add_argument(
        '--include-baseline',
        action='store_true',
    )

    args = parser.parse_args()

    if not 1 <= args.pairs <= 30:
        parser.error(
            'pairs must be between 1 and 30'
        )

    if not 1 <= args.iterations <= 10000:
        parser.error(
            'Invalid iterations'
        )

    if not 0 <= args.seed <= 9007199254740991:
        parser.error(
            'Invalid seed'
        )

    if not re.fullmatch(
        r'[0-9a-fA-F]{40}',
        args.source_revision,
    ):
        parser.error(
            'Expected full Git SHA'
        )

    minimax = Competitor(
        algorithm='minimax',

        config=AgentConfig(
            depth=2,
            candidate_limit=10,
            pruning=True,
        ),
    )

    config = AgentConfig(
        iterations=args.iterations,
        c=1.4,
        rollout='random',
    )

    baseline = Competitor(
        algorithm='mcts',
        config=config,
    )

    tactical = Competitor(
        algorithm='mcts_tactical',
        config=config,
    )

    plan = []

    if args.include_baseline:
        plan.append(
            ('baseline', baseline)
        )

    plan.append(
        ('tactical', tactical)
    )

    args.output.mkdir(
        parents=True,
        exist_ok=False,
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

        'completed_cases': [],
        'error': None,
    }

    manifest_path = (
        args.output / 'manifest.json'
    )

    write_json(
        manifest_path,
        manifest,
    )

    # Register only inside this CLI process.
    # The production API registry is unchanged.

    key = 'mcts_tactical'

    previous = AGENTS.get(key)

    AGENTS[key] = (
        TacticalMCTSAgent,
        True,
    )

    try:
        for name, competitor in plan:
            print(
                f'MiniMax vs {name}',
                flush=True,
            )

            def progress(completed, total):
                print(
                    f'Games: {completed}/{total}',
                    flush=True,
                )

            result = run_experiment(
                competitor_a=minimax,

                competitor_b=competitor,

                pairs=args.pairs,

                seed=args.seed,

                on_progress=progress,
            )

            validate_result(
                result,
                args.pairs,
            )

            filename = f'{name}.json'

            write_json(
                args.output / filename,

                {
                    'case': name,

                    'source_revision':
                        args.source_revision,

                    'result': asdict(result),
                },
            )

            summary = asdict(
                result.summary_b
            )

            manifest['completed_cases'].append({
                'case': name,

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
        if previous is None:
            AGENTS.pop(key, None)

        else:
            AGENTS[key] = previous

        manifest['finished_at'] = now()

        write_json(
            manifest_path,
            manifest,
        )


if __name__ == '__main__':
    main()