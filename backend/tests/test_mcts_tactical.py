from random import Random

import pytest

from app.agents.base import AgentConfig

from app.agents.mcts.tactical import (
    WINDOWS,
    bits,
    masks,
    threats,
    root_moves,
)

from app.agents.mcts.tactical_agent import (
    TacticalMCTSAgent,
)

from app.core.game import (
    GameState,
    SIZE,
    has_five,
)


def replay(moves):
    state = GameState.initial()

    for move in moves:
        state = state.play(move)

    return state


def flat(state):
    return [
        value

        for row in state.board

        for value in row
    ]


def oracle_wins(board, player):
    """
    Independent winning-move oracle.

    Uses the original Game Engine,
    not the new bitboard implementation.
    """

    result = set()

    for r in range(SIZE):
        for c in range(SIZE):
            if board[r][c]:
                continue

            copy = [
                list(row)
                for row in board
            ]

            copy[r][c] = player

            if has_five(
                tuple(map(tuple, copy)),
                r,
                c,
            ):
                result.add((r, c))

    return result


def oracle_danger(state, move):
    """
    Count immediate opponent wins and
    unrefutable winning forks after move.
    """

    after = state.play(move)

    if after.winner is not None:
        return 0

    enemy = after.to_move

    me = state.to_move

    count = 0

    for reply in after.legal_moves():
        next_state = after.play(reply)

        if next_state.winner == enemy:
            count += 1

        elif (
            next_state.winner is None

            and not oracle_wins(
                next_state.board,
                me,
            )

            and len(
                oracle_wins(
                    next_state.board,
                    enemy,
                )
            ) >= 2
        ):
            count += 1

    return count


# Actual game logs from:
# comparison__minimax_vs_mcts.json
#
# Experiment seed: 42.
#
# Tuple format:
# game number, history, old move, safe moves.

CASES = [
    (
        2,

        [
            (3, 4),
            (4, 4),
            (5, 5),
            (3, 5),
            (4, 3),
            (5, 3),
        ],

        (5, 2),

        {(6, 2), (2, 6)},
    ),

    (
        3,

        [
            (4, 4),
            (3, 4),
            (3, 3),
            (3, 5),
            (5, 5),
        ],

        (4, 3),

        {(6, 6), (2, 2)},
    ),

    (
        17,

        [
            (4, 4),
            (4, 5),
            (3, 5),
            (5, 3),
            (3, 3),
            (4, 2),
            (3, 4),
        ],

        (2, 2),

        {(3, 6), (3, 2)},
    ),
]


def test_window_count():
    assert (
        len(WINDOWS)
        == len(set(WINDOWS))
        == 140
    )

    assert all(
        window.bit_count() == 5

        for window in WINDOWS
    )


@pytest.mark.parametrize(
    'game,history,bad,good',
    CASES,

    ids=[
        'game2',
        'game3',
        'game17',
    ],
)
def test_real_loss_regression(
    game,
    history,
    bad,
    good,
):
    state = replay(history)

    assert oracle_danger(
        state,
        bad,
    ) > 0

    candidates = {
        divmod(i, SIZE)

        for i in root_moves(
            flat(state),
            state.to_move,
            Random(42),
        )
    }

    assert candidates == good

    assert all(
        oracle_danger(
            state,
            move,
        ) == 0

        for move in candidates
    )

    result = TacticalMCTSAgent().choose_move(
        state,

        AgentConfig(
            iterations=100,
            seed=42,
        ),
    )

    assert result.move in candidates


def test_bitboard_wins_match_core():
    rng = Random(17)

    for _ in range(15):
        state = GameState.initial()

        for _ in range(
            rng.randrange(8, 35)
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

        for player in (1, 2):
            own, opp = masks(
                flat(state),
                player,
            )

            wins, _ = threats(
                own,
                opp,
            )

            actual = {
                divmod(
                    bit.bit_length() - 1,
                    SIZE,
                )

                for bit in bits(wins)
            }

            expected = oracle_wins(
                state.board,
                player,
            )

            assert actual == expected


def test_immediate_win_has_priority():
    state = replay([
        (4, 0), (0, 0),
        (4, 1), (0, 1),
        (4, 2), (0, 2),
        (4, 3), (0, 3),
    ])

    result = TacticalMCTSAgent().choose_move(
        state,

        AgentConfig(
            iterations=1,
            seed=42,
        ),
    )

    assert result.move == (4, 4)

    assert result.value == 1.0


def test_forced_block():
    state = replay([
        (0, 0), (4, 0),
        (0, 2), (4, 1),
        (8, 0), (4, 2),
        (8, 2), (4, 3),
    ])

    result = TacticalMCTSAgent().choose_move(
        state,

        AgentConfig(
            iterations=1,
            seed=42,
        ),
    )

    assert result.move == (4, 4)


def test_broken_four():
    state = replay([
        (4, 0), (0, 0),
        (4, 1), (0, 2),
        (4, 3), (8, 0),
        (4, 4), (8, 2),
    ])

    result = TacticalMCTSAgent().choose_move(
        state,

        AgentConfig(
            iterations=1,
            seed=42,
        ),
    )

    assert result.move == (4, 2)


def test_own_fork():
    state = replay([
        (4, 3), (0, 0),
        (4, 4), (0, 2),
        (4, 5), (8, 8),
    ])

    result = TacticalMCTSAgent().choose_move(
        state,

        AgentConfig(
            iterations=20,
            seed=42,
        ),
    )

    assert result.move in {
        (4, 2),
        (4, 6),
    }

    assert len(
        oracle_wins(
            state.play(result.move).board,
            1,
        )
    ) >= 2


def test_seed_and_metrics():
    state = replay([
        (4, 4),
        (4, 5),
    ])

    config = AgentConfig(
        iterations=100,
        seed=99,
    )

    snapshot = state.board

    first = TacticalMCTSAgent().choose_move(
        state,
        config,
    )

    second = TacticalMCTSAgent().choose_move(
        state,
        config,
    )

    assert first == second

    assert first.move in state.legal_moves()

    assert first.iterations == 100

    assert 2 <= first.nodes <= 101

    assert 0 <= first.value <= 1

    assert state.board == snapshot


def test_unavoidable_double_threat_still_legal():
    state = replay([
        (0, 0), (4, 2),
        (0, 2), (4, 3),
        (8, 0), (4, 4),
        (8, 2), (4, 5),
    ])

    result = TacticalMCTSAgent().choose_move(
        state,

        AgentConfig(
            iterations=10,
            seed=42,
        ),
    )

    assert result.move in {
        (4, 1),
        (4, 6),
    }


def test_invalid_and_terminal():
    agent = TacticalMCTSAgent()

    state = GameState.initial()

    for config in (
        AgentConfig(iterations=0),

        AgentConfig(c=float('nan')),

        AgentConfig(rollout='heuristic'),
    ):
        with pytest.raises(ValueError):
            agent.choose_move(
                state,
                config,
            )

    terminal = replay([
        (4, 0), (0, 0),
        (4, 1), (0, 1),
        (4, 2), (0, 2),
        (4, 3), (0, 3),
        (4, 4),
    ])

    with pytest.raises(ValueError):
        agent.choose_move(
            terminal,
            AgentConfig(),
        )