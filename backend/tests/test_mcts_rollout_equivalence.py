from random import Random

from app.agents.mcts.fast_rollout import (
    move_masks,
    fork_targets,
    rollout_candidates,
    fast_rollout,
)

from app.agents.mcts.tactical import (
    FULL,
    WINDOWS,
    masks,
    threats,
)

from app.core.game import (
    GameState,
    SIZE,
)


def reference_masks(own, opp):

    free = FULL ^ (own | opp)

    result = [0, 0, 0]

    for window in WINDOWS:

        if window & opp:
            continue

        count = (
            window & own
        ).bit_count()

        if 2 <= count <= 4:
            result[4 - count] |= (
                window & free
            )

    return tuple(result)


def reference_forks(own, opp):

    _, pairs = threats(own, opp)

    return {
        move: targets

        for move, targets in pairs.items()

        if targets.bit_count() >= 2
    }


def reference_candidates(own, opp):

    free = FULL ^ (own | opp)

    wins, forcing, building = (
        reference_masks(own, opp)
    )

    if wins:
        return wins

    (
        enemy_wins,
        enemy_forcing,
        enemy_building,
    ) = reference_masks(opp, own)

    if enemy_wins:
        return enemy_wins

    forks = (
        reference_forks(own, opp)
        if forcing
        else {}
    )

    if forks:
        return sum(forks)

    enemy_forks = (
        reference_forks(opp, own)
        if enemy_forcing
        else {}
    )

    if enemy_forks:

        safe, partial = free, 0

        for move, targets in enemy_forks.items():

            defense = move | (
                targets
                if targets.bit_count() == 2
                else 0
            )

            safe &= defense

            partial |= defense

        if safe:
            return (
                (safe & forcing)
                or safe
            )

        return forcing or partial

    if forcing:
        return forcing

    if enemy_forcing:
        return enemy_forcing

    if building or enemy_building:
        return (
            (building & enemy_building)
            or building
            or enemy_building
        )

    return (
        free & (1 << (4*SIZE+4))
    ) or free


def test_patterns_and_candidates_equivalent():

    rng = Random(1234)

    for _ in range(2000):

        board = [
            rng.randrange(3)
            for _ in range(SIZE*SIZE)
        ]

        own, opp = masks(board, 1)

        expected = reference_masks(
            own,
            opp,
        )

        assert move_masks(
            own,
            opp,
        ) == expected

        assert fork_targets(
            own,
            opp,
        ) == reference_forks(
            own,
            opp,
        )

        if (own | opp) != FULL:

            candidates = reference_candidates(
                own,
                opp,
            )

            assert rollout_candidates(
                own,
                opp,
            ) == candidates

            assert rollout_candidates(
                own,
                opp,
                expected,
            ) == candidates

            assert candidates

            assert not candidates & (own | opp)


def reference_rollout(state, rng):

    while state.winner is None:

        board = [
            v
            for row in state.board
            for v in row
        ]

        own, opp = masks(
            board,
            state.to_move,
        )

        if reference_masks(own, opp)[0]:
            return state.to_move

        mask = reference_candidates(
            own,
            opp,
        )

        moves = [
            divmod(i, SIZE)

            for i in range(SIZE*SIZE)

            if mask & (1 << i)
        ]

        state = state.play(
            moves[
                rng.randrange(len(moves))
            ]
        )

    return state.winner


def test_rollout_outcome_and_rng_equivalent():

    rng = Random(2027)

    checked = 0

    for index in range(100):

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

        snapshot = board[:]

        actual_rng = Random(index)

        expected_rng = Random(index)

        assert fast_rollout(
            board,
            state.to_move,
            actual_rng,
        ) == reference_rollout(
            state,
            expected_rng,
        )

        assert (
            actual_rng.getstate()
            == expected_rng.getstate()
        )

        assert board == snapshot

        checked += 1

    assert checked >= 50