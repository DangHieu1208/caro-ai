"""Equivalent bit-parallel tactical playouts with fused pattern scanning."""

from random import Random

from app.core.game import SIZE
from app.agents.mcts.tactical import FULL, masks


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

SHIFTS = tuple(
    (s, 2*s, 3*s, 4*s, starts)
    for s, starts in LINES
)

CENTER = 1 << (4 * SIZE + 4)


def spread(starts: int, stride: int) -> int:
    pair = starts | (starts << stride)

    return (
        pair
        | (pair << (2*stride))
        | (starts << (4*stride))
    )


def _scan(own: int, opp: int):
    """
    Return win/force/build masks
    and exact-three window starts.
    """

    free = FULL ^ (own | opp)

    win = force = build = 0

    triples = []

    if own.bit_count() < 2:
        return 0, 0, 0, triples

    for s, s2, s3, s4, starts in SHIFTS:

        valid = starts & ~(
            opp
            | (opp >> s)
            | (opp >> s2)
            | (opp >> s3)
            | (opp >> s4)
        )

        if not valid:
            continue

        a, b, c, d, e = (
            own,
            own >> s,
            own >> s2,
            own >> s3,
            own >> s4,
        )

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

        four = valid & high & ~mid & ~low

        three = valid & ~high & mid & low

        two = valid & ~high & mid & ~low

        if four:
            pair = four | (four << s)

            win |= (
                pair
                | (pair << s2)
                | (four << s4)
            )

        if three:
            pair = three | (three << s)

            force |= (
                pair
                | (pair << s2)
                | (three << s4)
            )

            triples.append((s, three))

        if two:
            pair = two | (two << s)

            build |= (
                pair
                | (pair << s2)
                | (two << s4)
            )

    return (
        win & free,
        force & free,
        build & free,
        triples,
    )


def move_masks(
    own: int,
    opp: int,
) -> tuple[int, int, int]:

    win, force, build, _ = _scan(
        own,
        opp,
    )

    return win, force, build


def _forks(triples, free):
    """
    Construct fork targets directly from windows
    containing exactly three stones.
    """

    pairs = {}

    for stride, starts in triples:

        line = (
            1
            | (1 << stride)
            | (1 << (2*stride))
            | (1 << (3*stride))
            | (1 << (4*stride))
        )

        while starts:
            start = starts & -starts

            starts ^= start

            missing = (
                line << (start.bit_length() - 1)
            ) & free

            a = missing & -missing

            b = missing ^ a

            pairs[a] = pairs.get(a, 0) | b

            pairs[b] = pairs.get(b, 0) | a

    return {
        move: targets

        for move, targets in pairs.items()

        if targets.bit_count() >= 2
    }


def fork_targets(
    own: int,
    opp: int,
) -> dict[int, int]:

    return _forks(
        _scan(own, opp)[3],
        FULL ^ (own | opp),
    )


def _candidates(
    own,
    opp,
    own_scan,
    enemy_scan,
):
    free = FULL ^ (own | opp)

    wins, forcing, building, triples = own_scan

    # Immediate win.

    if wins:
        return wins

    (
        enemy_wins,
        enemy_forcing,
        enemy_building,
        enemy_triples,
    ) = enemy_scan

    # Forced defense.

    if enemy_wins:
        return enemy_wins

    # Create a winning fork.

    forks = (
        _forks(triples, free)
        if forcing
        else {}
    )

    if forks:
        return sum(forks)

    # Defend opponent forks.

    enemy_forks = (
        _forks(enemy_triples, free)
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

        return forcing or partial

    # Create a forcing threat.

    if forcing:
        return forcing

    # Prevent opponent forcing threats.

    if enemy_forcing:
        return enemy_forcing

    # Build promising patterns.

    if building or enemy_building:
        return (
            (building & enemy_building)
            or building
            or enemy_building
        )

    return free & CENTER or free


def rollout_candidates(
    own: int,
    opp: int,
    own_masks=None,
) -> int:

    scan = _scan(own, opp)

    if own_masks is not None:
        scan = (*own_masks, scan[3])

    if scan[0]:
        return scan[0]

    return _candidates(
        own,
        opp,
        scan,
        _scan(opp, own),
    )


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

        scan = _scan(own, opp)

        if scan[0]:
            return player

        move = choose_bit(
            _candidates(
                own,
                opp,
                scan,
                _scan(opp, own),
            ),
            rng,
        )

        own, opp = (
            opp,
            own | move,
        )

        player = 3 - player

    return 0