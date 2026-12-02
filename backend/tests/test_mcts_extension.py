import csv
import json

from dataclasses import replace

import pytest

from app.agents.base import AgentConfig

from app.experiments import mcts_extension

from app.experiments.runner import Competitor

from app.experiments.scenarios import ExperimentCase


def test_extension_plan():
    cases = mcts_extension.build_extension_plan()

    assert len(cases) == 3

    assert len(cases) * 10 * 2 == 60

    assert [
        case.id for case in cases
    ] == [
        'baseline_vs_heuristic',
        'baseline_vs_minimax',
        'heuristic_vs_minimax',
    ]


def test_same_mcts_budget():
    cases = mcts_extension.build_extension_plan()

    baseline = cases[0].competitor_a
    heuristic = cases[0].competitor_b

    assert baseline.algorithm == 'mcts'
    assert heuristic.algorithm == 'mcts'

    assert baseline.config.rollout == 'random'

    assert heuristic.config.rollout == 'heuristic'

    assert baseline.config.iterations == 300

    assert baseline.config.c == 1.4

    assert replace(
        baseline.config,
        rollout='heuristic',
    ) == heuristic.config


def test_fixed_minimax_opponent():
    cases = mcts_extension.build_extension_plan()

    assert (
        cases[1].competitor_b
        == cases[2].competitor_b
    )

    assert (
        cases[1].competitor_a
        == cases[0].competitor_a
    )

    assert (
        cases[2].competitor_a
        == cases[0].competitor_b
    )


def test_invalid_pairs(tmp_path):
    with pytest.raises(
        ValueError,
        match='10-30 pairs',
    ):
        mcts_extension.execute(
            pairs=9,
            seed=42,
            source_revision='a' * 40,
            output=tmp_path / 'results',
        )


def test_invalid_revision(tmp_path):
    with pytest.raises(
        ValueError,
        match='full Git SHA',
    ):
        mcts_extension.execute(
            pairs=10,
            seed=42,
            source_revision='invalid',
            output=tmp_path / 'results',
        )


def test_export(tmp_path, monkeypatch):
    random = Competitor(
        algorithm='random',
        config=AgentConfig(),
    )

    case = ExperimentCase(
        id='test_case',
        label='Test export',
        competitor_a=random,
        competitor_b=random,
    )

    monkeypatch.setattr(
        mcts_extension,
        'build_extension_plan',
        lambda: (case,),
    )

    output = tmp_path / 'results'

    parameters = {
        'pairs': 10,
        'seed': 42,
        'source_revision': 'a' * 40,
        'output': output,
        'smoke': True,
    }

    mcts_extension.execute(**parameters)

    manifest = json.loads(
        (output / 'manifest.json').read_text(
            encoding='utf-8'
        )
    )

    assert manifest['status'] == 'completed'

    assert manifest['total_games'] == 2

    assert len(
        manifest['completed_cases']
    ) == 1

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
        (output / 'test_case.json').read_text(
            encoding='utf-8'
        )
    )

    assert len(raw['result']['games']) == 2

    with pytest.raises(FileExistsError):
        mcts_extension.execute(**parameters)