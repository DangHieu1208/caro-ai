from dataclasses import replace

import pytest

from fastapi.testclient import TestClient

from app.agents.base import AgentConfig

from app.agents.registry import AGENTS

from app.agents.mcts.agent import MCTSAgent

from app.agents.mcts.dispatcher import (
    MCTSDispatcher,
)

from app.agents.mcts.policy_agent import (
    CombinedMCTSAgent,
)

from app.core.game import GameState

from app.experiments.runner import run_experiment

from app.experiments.scenarios import (
    build_scenarios,
)

from app.experiments.official_runner import (
    validate_result,
)

from app.schemas import ExperimentRequest

from app.main import app


client = TestClient(app)


def sample_state():
    return (
        GameState.initial()
        .play((4, 4))
        .play((4, 5))
        .play((3, 4))
    )


@pytest.mark.parametrize(
    'mode',
    ['random', 'heuristic', 'combined'],
)
def test_dispatcher_preserves_agent_result(mode):

    state = sample_state()

    config = AgentConfig(
        iterations=30,
        c=1.4,
        seed=42,
        rollout=mode,
    )

    if mode == 'combined':
        expected = CombinedMCTSAgent().choose_move(
            state,
            replace(
                config,
                rollout='heuristic',
            ),
        )

    else:
        expected = MCTSAgent().choose_move(
            state,
            config,
        )

    actual = MCTSDispatcher().choose_move(
        state,
        config,
    )

    assert actual == expected


def test_registry_uses_dispatcher():

    agent, ready = AGENTS['mcts']

    assert ready

    assert agent is MCTSDispatcher


@pytest.mark.parametrize(
    'mode',
    ['random', 'heuristic', 'combined'],
)
def test_move_endpoint_supports_all_modes(mode):

    state = sample_state()

    response = client.post(
        '/api/move',

        json={
            'board': state.board,

            'player': state.to_move,

            'algorithm': 'mcts',

            'config': {
                'iterations': 30,
                'c': 1.4,
                'seed': 42,
                'rollout': mode,
            },
        },
    )

    assert response.status_code == 200

    data = response.json()

    move = tuple(data['move'])

    assert move in state.legal_moves()

    expected = state.play(move)

    assert data['board'] == [
        list(row)
        for row in expected.board
    ]

    assert data['winner'] == expected.winner

    assert data['to_move'] == expected.to_move

    metrics = data['metrics']

    assert metrics['iterations'] == 30

    assert 2 <= metrics['nodes'] <= 31

    assert 0 <= metrics['value'] <= 1

    assert metrics['elapsed_ms'] >= 0


def test_invalid_mode_rejected():

    state = sample_state()

    response = client.post(
        '/api/move',

        json={
            'board': state.board,

            'player': state.to_move,

            'algorithm': 'mcts',

            'config': {
                'rollout': 'invalid',
            },
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    'scenario',
    ['comparison', 'uct_c', 'iterations'],
)
def test_official_presets_preserve_baseline(scenario):

    request = ExperimentRequest(
        scenario=scenario,
        pairs=10,
        seed=42,
    )

    cases = build_scenarios(request)

    mcts_competitors = [
        competitor

        for case in cases

        for competitor in (
            case.competitor_a,
            case.competitor_b,
        )

        if competitor.algorithm == 'mcts'
    ]

    assert mcts_competitors

    assert all(
        competitor.config.rollout == 'random'

        for competitor in mcts_competitors
    )


def test_custom_combined_experiment():

    request = ExperimentRequest(
        scenario='custom',

        pairs=1,

        seed=42,

        competitor_a={
            'algorithm': 'random',
        },

        competitor_b={
            'algorithm': 'mcts',

            'config': {
                'iterations': 3,
                'c': 1.4,
                'rollout': 'combined',
            },
        },
    )

    case = build_scenarios(request)[0]

    assert (
        case.competitor_b.config.rollout
        == 'combined'
    )

    result = run_experiment(
        competitor_a=case.competitor_a,

        competitor_b=case.competitor_b,

        pairs=1,

        seed=42,
    )

    validate_result(result, 1)

    assert len(result.games) == 2

    assert result.summary_b.games == 2

    assert (
        result.competitor_b.config.rollout
        == 'combined'
    )