"""Bit-parallel tactical playouts for the 9x9 game."""

from random import Random

from app.core.game import SIZE

from app.agents.mcts.tactical import (
    FULL, bits, masks, threats,
)


DIRECTIONS = (
    (0, 1),
    (1, 0),
    (1, 1),
    (1, -1),
)

LINES = tuple(
    (
        dr * SIZE + dc,

        sum(
            1 << (r * SIZE + c)

            for r in range(SIZE)
            for c in range(SIZE)

            if 0 <= r + 4 * dr < SIZE
            and 0 <= c + 4 * dc < SIZE
        ),
    )

    for dr, dc in DIRECTIONS
)

CENTER = 1 << (4 * SIZE + 4)


def spread(starts: int, stride: int) -> int:
    return (
        starts
        | (starts << stride)
        | (starts << (2 * stride))
        | (starts << (3 * stride))
        | (starts << (4 * stride))
    )


def move_masks(
    own: int,
    opp: int,
) -> tuple[int, int, int]:
    """
    Empty cells in unblocked windows containing
    exactly 4, 3 or 2 own stones.
    """

    free = FULL ^ (own | opp)

    win = force = build = 0

    for s, starts in LINES:
        a = own
        b = own >> s
        c = own >> (2 * s)
        d = own >> (3 * s)
        e = own >> (4 * s)

        # Bit-parallel population count.

        u, v = a ^ b, c ^ d

        h, k = a & b, c & d

        carry = u & v

        low = u ^ v

        mid = h ^ k ^ carry

        high = (
            (h & k)
            | (carry & (h | k))
        )

        carry = low & e

        high |= mid & carry

        mid ^= carry

        low ^= e

        # Only valid, unblocked windows.

        valid = starts & ~(
            opp
            | (opp >> s)
            | (opp >> (2 * s))
            | (opp >> (3 * s))
            | (opp >> (4 * s))
        )

        win |= spread(
            valid & high & ~mid & ~low,
            s,
        )

        force |= spread(
            valid & ~high & mid & low,
            s,
        )

        build |= spread(
            valid & ~high & mid & ~low,
            s,
        )

    return (
        win & free,
        force & free,
        build & free,
    )


def fork_targets(
    own: int,
    opp: int,
) -> dict[int, int]:

    _, pairs = threats(own, opp)

    return {
        move: targets

        for move, targets in pairs.items()

        if targets.bit_count() >= 2
    }


def rollout_candidates(
    own: int,
    opp: int,
    own_masks=None,
) -> int:

    free = FULL ^ (own | opp)

    wins, forcing, building = (
        move_masks(own, opp)

        if own_masks is None

        else own_masks
    )

    # 1. Immediate win.

    if wins:
        return wins

    enemy_wins, enemy_forcing, enemy_building = (
        move_masks(opp, own)
    )

    # 2. Forced defense.

    if enemy_wins:
        return enemy_wins

    # 3. Create a winning fork.

    forks = (
        fork_targets(own, opp)

        if forcing

        else {}
    )

    if forks:
        return sum(forks)

    # 4. Defend enemy forks.

    enemy_forks = (
        fork_targets(opp, own)

        if enemy_forcing

        else {}
    )

    if enemy_forks:
        safe = free
        partial = 0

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

        # No single direct defense covers every fork.
        # Prefer forcing counterplay when available.

        return forcing or partial

    # 5. Create a forcing threat.

    if forcing:
        return forcing

    # 6. Prevent enemy forcing threats.

    if enemy_forcing:
        return enemy_forcing

    # 7. Build promising patterns.

    if building or enemy_building:
        return (
            (building & enemy_building)
            or building
            or enemy_building
        )

    # 8. Opening or fallback.

    return free & CENTER or free


def choose_bit(
    mask: int,
    rng: Random,
) -> int:

    index = rng.randrange(
        mask.bit_count()
    )

    for _ in range(index):
        mask &= mask - 1

    return mask & -mask


def fast_rollout(
    board: list[int],
    to_move: int,
    rng: Random,
) -> int:
    """
    Input must be non-terminal.

    Returns:
        0: draw
        1: X wins
        2: O wins

    Never mutates the input board.
    """

    own, opp = masks(
        board,
        to_move,
    )

    player = to_move

    while (own | opp) != FULL:

        own_masks = move_masks(
            own,
            opp,
        )

        if own_masks[0]:
            # A legal winning placement
            # immediately ends the game.

            return player

        move = choose_bit(
            rollout_candidates(
                own,
                opp,
                own_masks,
            ),

            rng,
        )

        own, opp = (
            opp,
            own | move,
        )

        player = 3 - player

    return 0