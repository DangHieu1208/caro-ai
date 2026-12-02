"""Tactical expansion for Caro; does not change the original MCTS."""

from random import Random

from app.core.game import SIZE

from app.agents.mcts.board import (
    CENTER_CELLS,
    nearby_empty,
    quick_tactical_score,
)


FULL = (1 << (SIZE * SIZE)) - 1

WINDOWS = tuple(
    sum(
        1 << (
            (r + k * dr) * SIZE
            + c + k * dc
        )
        for k in range(5)
    )

    for dr, dc in (
        (0, 1),
        (1, 0),
        (1, 1),
        (1, -1),
    )

    for r in range(SIZE)
    for c in range(SIZE)

    if (
        0 <= r + 4 * dr < SIZE
        and 0 <= c + 4 * dc < SIZE
    )
)

BRANCH_LIMIT = 12


def bits(mask):
    """Iterate over individual set bits."""

    while mask:
        bit = mask & -mask

        yield bit

        mask ^= bit


def masks(board, player):
    """Convert a flat board into two bitboards."""

    own = opp = 0

    for idx, stone in enumerate(board):
        if stone == player:
            own |= 1 << idx

        elif stone:
            opp |= 1 << idx

    return own, opp


def threats(own, opp):
    """
    Return immediate winning cells and newly created
    winning cells associated with each possible move.

    pairs[move] contains the new winning cells
    created by playing that move.
    """

    free = FULL ^ (own | opp)

    wins = 0

    pairs = {}

    for window in WINDOWS:
        if window & opp:
            continue

        missing = window & free

        count = missing.bit_count()

        if count == 1:
            wins |= missing

        elif count == 2:
            a = missing & -missing

            b = missing ^ a

            pairs[a] = pairs.get(a, 0) | b

            pairs[b] = pairs.get(b, 0) | a

    return wins, pairs


def opponent_fork_count(own, opp):
    """
    Count opponent fork moves that cannot be
    refuted by an immediate own win.

    Precondition:
        opponent has no immediate winning move.
    """

    own_wins, _ = threats(
        own,
        opp,
    )

    _, opp_pairs = threats(
        opp,
        own,
    )

    return sum(
        targets.bit_count() >= 2

        and (own_wins & ~move) == 0

        for move, targets in opp_pairs.items()
    )


def rank(
    board,
    player,
    candidates,
    rng,
    limit=BRANCH_LIMIT,
):
    """Rank candidate moves from worst to best."""

    moves = [
        bit.bit_length() - 1

        for bit in bits(candidates)
    ]

    rng.shuffle(moves)

    moves.sort(
        key=lambda i: quick_tactical_score(
            board,
            i,
            player,
            3 - player,
        )
    )

    # MCTS expands moves by popping from the tail.
    return moves[-limit:]


def root_moves(board, player, rng):
    """Full tactical filtering at the root node."""

    own, opp = masks(
        board,
        player,
    )

    free = FULL ^ (own | opp)

    own_wins, own_pairs = threats(
        own,
        opp,
    )

    # Priority 1: win immediately.
    if own_wins:
        return rank(
            board,
            player,
            own_wins,
            rng,
        )

    opp_wins, _ = threats(
        opp,
        own,
    )

    # Priority 2: block immediate threats.
    if opp_wins:
        return rank(
            board,
            player,
            opp_wins,
            rng,
        )

    # Opening: prefer the central region.
    if not (own | opp):
        return rank(
            board,
            player,

            sum(
                1 << i
                for i in CENTER_CELLS
            ),

            rng,
        )

    # Priority 3: create two distinct winning cells.
    forks = sum(
        move

        for move, targets in own_pairs.items()

        if targets.bit_count() >= 2
    )

    if forks:
        return rank(
            board,
            player,
            forks,
            rng,
        )

    # Priority 4:
    # prevent the opponent from creating a winning fork.
    #
    # Evaluate ALL legal root moves,
    # not only the R1 neighborhood.

    best = None

    selected = 0

    for move in bits(free):
        danger = opponent_fork_count(
            own | move,
            opp,
        )

        if best is None or danger < best:
            best = danger

            selected = move

        elif danger == best:
            selected |= move

    # If every move is dangerous,
    # minimize the number of opponent fork moves.
    #
    # This does not claim that the selected
    # position is completely safe.

    return rank(
        board,
        player,
        selected,
        rng,
    )


def tree_moves(board, player, rng):
    """
    Cheaper tactical expansion below the root.

    No exhaustive opponent fork scan.
    """

    own, opp = masks(
        board,
        player,
    )

    own_wins, pairs = threats(
        own,
        opp,
    )

    if own_wins:
        return rank(
            board,
            player,
            own_wins,
            rng,
        )

    opp_wins, _ = threats(
        opp,
        own,
    )

    if opp_wins:
        return rank(
            board,
            player,
            opp_wins,
            rng,
        )

    forks = sum(
        move

        for move, targets in pairs.items()

        if targets.bit_count() >= 2
    )

    if forks:
        return rank(
            board,
            player,
            forks,
            rng,
        )

    candidates = nearby_empty(board) or [
        i

        for i, value in enumerate(board)

        if not value
    ]

    return rank(
        board,
        player,

        sum(
            1 << i
            for i in candidates
        ),

        rng,
    )