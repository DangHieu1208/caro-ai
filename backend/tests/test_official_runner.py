import csv
import json
from dataclasses import replace

import pytest

from app.agents.base import AgentConfig
from app.experiments import official_runner
from app.experiments.runner import (
    Competitor,
    run_experiment,
)
from app.experiments.scenarios import ExperimentCase


def random_competitor():
    return Competitor(
        algorithm='random',
        config=AgentConfig(),
    )


def test_official_plan():
    plan = official_runner.build_plan(
        'all',
        10,
        42,
    )

    assert len(plan) == 10

    assert len(plan) * 10 * 2 == 200

    assert sum(
        name == 'comparison'
        for name, _ in plan
    ) == 3

    assert sum(
        name == 'uct_c'
        for name, _ in plan
    ) == 4

    assert sum(
        name == 'iterations'
        for name, _ in plan
    ) == 3


def test_uct_sweep():
    plan = official_runner.build_plan(
        'uct_c',
        10,
        42,
    )

    configs = [
        case.competitor_a.config
        for _, case in plan
    ]

    assert [
        config.c
        for config in configs
    ] == [0.5, 1.0, 1.4, 2.0]

    assert all(
        config.iterations == 300
        for config in configs
    )


def test_iteration_sweep():
    plan = official_runner.build_plan(
        'iterations',
        10,
        42,
    )

    configs = [
        case.competitor_a.config
        for _, case in plan
    ]

    assert [
        config.iterations
        for config in configs
    ] == [100, 300, 500]

    assert all(
        config.c == 1.4
        for config in configs
    )


def test_smoke_plan():
    plan = official_runner.build_plan(
        'all',
        10,
        42,
        smoke=True,
    )

    assert len(plan) == 1

    assert plan[0][1].id == 'minimax_vs_mcts'


def test_invalid_sample_size():
    with pytest.raises(ValueError):
        official_runner.build_plan(
            'all',
            9,
            42,
        )


def test_validate_result():
    competitor = random_competitor()

    result = run_experiment(
        competitor,
        competitor,
        pairs=1,
        seed=42,
    )

    official_runner.validate_result(
        result,
        1,
    )

    invalid_summary = replace(
        result.summary_a,
        games=99,
    )

    invalid_result = replace(
        result,
        summary_a=invalid_summary,
    )

    with pytest.raises(RuntimeError):
        official_runner.validate_result(
            invalid_result,
            1,
        )


def test_export_and_overwrite_protection(
    tmp_path,
    monkeypatch,
):
    competitor = random_competitor()

    case = ExperimentCase(
        id='random_test',
        label='Random test',
        competitor_a=competitor,
        competitor_b=competitor,
    )

    monkeypatch.setattr(
        official_runner,
        'build_plan',
        lambda *args, **kwargs: [
            ('comparison', case),
        ],
    )

    output = tmp_path / 'results'

    parameters = {
        'scenario': 'all',
        'pairs': 10,
        'seed': 42,
        'source_revision': 'a' * 40,
        'output': output,
        'smoke': True,
    }

    official_runner.execute(**parameters)

    manifest = json.loads(
        (output / 'manifest.json').read_text(
            encoding='utf-8'
        )
    )

    assert manifest['status'] == 'completed'
    assert manifest['mode'] == 'smoke'
    assert manifest['total_games'] == 2

    with (output / 'summary.csv').open(
        encoding='utf-8-sig',
        newline='',
    ) as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 2

    assert all(
        int(row['games']) == 2
        for row in rows
    )

    raw = json.loads(
        (
            output / 'comparison__random_test.json'
        ).read_text(encoding='utf-8')
    )

    assert len(raw['result']['games']) == 2

    with pytest.raises(FileExistsError):
        official_runner.execute(**parameters)
