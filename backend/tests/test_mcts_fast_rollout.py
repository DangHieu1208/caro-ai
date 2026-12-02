from random import Random

import pytest

from app.agents.base import AgentConfig

from app.agents.mcts.fast_rollout import (
    move_masks,
    rollout_candidates,
    fast_rollout,
)

from app.agents.mcts.policy_agent import (
    FastRolloutMCTSAgent,
    CombinedMCTSAgent,
)

from app.agents.mcts.tactical import (
    FULL,
    WINDOWS,
    masks,
)

from app.core.game import GameState


def cells(*positions):
    return sum(
        1 << (r * 9 + c)

        for r, c in positions
    )


def replay(moves):
    state = GameState.initial()

    for move in moves:
        state = state.play(move)

    return state


def test_masks_against_window_oracle():
    rng = Random(123)

    for _ in range(500):
        board = [
            rng.randrange(3)

            for _ in range(81)
        ]

        own, opp = masks(board, 1)

        expected = [0, 0, 0]

        for window in WINDOWS:
            if window & opp:
                continue

            n = (
                window & own
            ).bit_count()

            if 2 <= n <= 4:
                expected[4 - n] |= (
                    window
                    & (FULL ^ (own | opp))
                )

        assert move_masks(
            own,
            opp,
        ) == tuple(expected)


def test_no_row_wrap():
    own = cells(
        (0, 7),
        (0, 8),
        (1, 0),
        (1, 1),
    )

    assert move_masks(
        own,
        0,
    )[0] == 0


def test_win_before_block():
    own = cells(
        *[(4, c) for c in range(4)]
    )

    opp = cells(
        *[(0, c) for c in range(4)]
    )

    assert rollout_candidates(
        own,
        opp,
    ) == cells((4, 4))


def test_forced_block():
    own = cells(
        (0, 0),
        (0, 2),
        (8, 0),
        (8, 2),
    )

    opp = cells(
        *[(4, c) for c in range(4)]
    )

    assert rollout_candidates(
        own,
        opp,
    ) == cells((4, 4))


def test_own_fork():
    own = cells(
        (4, 3),
        (4, 4),
        (4, 5),
    )

    opp = cells(
        (0, 0),
        (0, 2),
        (8, 8),
    )

    assert rollout_candidates(
        own,
        opp,
    ) == cells(
        (4, 2),
        (4, 6),
    )


def test_defend_fork():
    own = cells(
        (0, 0),
        (0, 8),
        (8, 0),
    )

    opp = cells(
        (4, 3),
        (4, 4),
        (4, 5),
    )

    assert rollout_candidates(
        own,
        opp,
    ) == cells(
        (4, 2),
        (4, 6),
    )


def test_rollout_is_legal_and_deterministic():
    rng = Random(7)

    for _ in range(100):

        state = GameState.initial()

        for _ in range(
            rng.randrange(0, 40)
        ):
            if state.winner is not None:
                break

            state = state.play(
                rng.choice(
                    state.legal_moves()
                )
            )

        if state.winner is not None:
            continue

        board = [
            v

            for row in state.board

            for v in row
        ]

        original = board.copy()

        own, opp = masks(
            board,
            state.to_move,
        )

        candidates = rollout_candidates(
            own,
            opp,
        )

        assert candidates

        assert candidates & (own | opp) == 0

        a = fast_rollout(
            board,
            state.to_move,
            Random(42),
        )

        b = fast_rollout(
            board,
            state.to_move,
            Random(42),
        )

        assert a == b

        assert a in (0, 1, 2)

        assert board == original


def test_last_cell_draw():
    board = [
        1 if (r + 2*c) % 4 < 2 else 2

        for r in range(9)
        for c in range(9)
    ]

    board[0] = 0

    assert fast_rollout(
        board,
        1,
        Random(7),
    ) == 0


@pytest.mark.parametrize(
    'agent_cls',
    [
        FastRolloutMCTSAgent,
        CombinedMCTSAgent,
    ],
)
def test_agent_contract(agent_cls):
    state = replay([
        (4, 4),
        (4, 5),
        (3, 4),
    ])

    cfg = AgentConfig(
        iterations=30,
        seed=42,
        rollout='heuristic',
    )

    first = agent_cls().choose_move(
        state,
        cfg,
    )

    assert first == agent_cls().choose_move(
        state,
        cfg,
    )

    assert first.move in state.legal_moves()

    assert first.iterations == 30

    assert 2 <= first.nodes <= 31

    assert 0 <= first.value <= 1