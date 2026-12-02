import pytest

from fastapi.testclient import TestClient

from app.agents.registry import AGENTS
from app.core.game import GameState
from app.main import app


client = TestClient(app)


def payload(algorithm='random'):
    return {
        'board': [[0] * 9 for _ in range(9)],
        'player': 1,
        'algorithm': algorithm,
        'config': {
            'seed': 42,
            'depth': 2,
            'candidate_limit': 10,
            'iterations': 100,
            'c': 1.4,
            'rollout': 'random',
        },
    }


@pytest.mark.parametrize(
    'algorithm',
    ['random', 'minimax', 'mcts'],
)
def test_move_endpoint(algorithm):
    request = payload(algorithm)

    response = client.post(
        '/api/move',
        json=request,
    )

    assert response.status_code == 200

    data = response.json()

    r, c = data['move']

    assert 0 <= r < 9
    assert 0 <= c < 9

    state = GameState.initial()
    expected = state.play((r, c))

    assert data['board'] == [
        list(row)
        for row in expected.board
    ]

    assert data['to_move'] == 2
    assert data['winner'] is None
    assert data['metrics']['elapsed_ms'] >= 0


def test_minimax_metrics():
    response = client.post(
        '/api/move',
        json=payload('minimax'),
    )

    assert response.status_code == 200

    metrics = response.json()['metrics']

    assert metrics['nodes'] > 0
    assert metrics['cutoffs'] >= 0
    assert metrics['depth'] == 2
    assert metrics['value'] is not None
    assert metrics['iterations'] is None


@pytest.mark.parametrize(
    'rollout',
    ['random', 'heuristic'],
)
def test_mcts_metrics(rollout):
    request = payload('mcts')

    request['config']['rollout'] = rollout

    response = client.post(
        '/api/move',
        json=request,
    )

    assert response.status_code == 200

    metrics = response.json()['metrics']

    assert metrics['iterations'] == 100
    assert 2 <= metrics['nodes'] <= 101
    assert 0 <= metrics['value'] <= 1
    assert metrics['cutoffs'] is None
    assert metrics['depth'] is None


def test_not_integrated(monkeypatch):
    agent, _ = AGENTS['mcts']

    monkeypatch.setitem(
        AGENTS,
        'mcts',
        (agent, False),
    )

    response = client.post(
        '/api/move',
        json=payload('mcts'),
    )

    assert response.status_code == 501


def test_out_of_turn():
    request = payload()
    request['player'] = 2

    response = client.post(
        '/api/move',
        json=request,
    )

    assert response.status_code == 422


def test_registry():
    response = client.get('/api/agents')

    assert response.status_code == 200

    assert {
        agent['id']: agent['ready']
        for agent in response.json()
    } == {
        'random': True,
        'minimax': True,
        'mcts': True,
    }
