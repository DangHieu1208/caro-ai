from app.core.game import SIZE, GameState

CELLS = SIZE * SIZE
DIRECTIONS = ((1, 0), (0, 1), (1, 1), (1, -1))


def _build_neighbors(radius: int) -> tuple[tuple[int, ...], ...]:
    table: list[tuple[int, ...]] = []
    for r in range(SIZE):
        for c in range(SIZE):
            neighbors: list[int] = []
            for dr in range(-radius, radius + 1):
                nr = r + dr
                if not (0 <= nr < SIZE):
                    continue
                for dc in range(-radius, radius + 1):
                    nc = c + dc
                    if (dr != 0 or dc != 0) and 0 <= nc < SIZE:
                        neighbors.append(nr * SIZE + nc)
            table.append(tuple(neighbors))
    return tuple(table)


NEIGHBORS_R1 = _build_neighbors(1)
NEIGHBORS_R2 = _build_neighbors(2)

CENTER_CELLS: tuple[int, ...] = tuple(
    r * SIZE + c for r in range(3, 6) for c in range(3, 6)
)

CENTER_BONUS: tuple[float, ...] = tuple(
    1.0 / (1.0 + (idx // SIZE - 4) ** 2 + (idx % SIZE - 4) ** 2)
    for idx in range(CELLS)
)


def to_flat(state: GameState) -> tuple[list[int], int]:
    """Convert immutable 9x9 GameState board to a flat 81-int list and stone count."""
    flat = [cell for row in state.board for cell in row]
    stones = sum(1 for cell in flat if cell != 0)
    return flat, stones


def has_five_at(board: list[int], idx: int) -> bool:
    """Return True iff the stone at idx completes >=5 contiguous stones (matches core.has_five)."""
    player = board[idx]
    if not player:
        return False
    row, col = divmod(idx, SIZE)
    for dr, dc in DIRECTIONS:
        count = 1
        for sign in (-1, 1):
            r = row + sign * dr
            c = col + sign * dc
            while 0 <= r < SIZE and 0 <= c < SIZE and board[r * SIZE + c] == player:
                count += 1
                r += sign * dr
                c += sign * dc
        if count >= 5:
            return True
    return False


def nearby_empty(board: list[int], neighbors_table: tuple[tuple[int, ...], ...]) -> list[int]:
    """Collect empty cell indices within the given neighborhood of any existing stone."""
    seen = bytearray(CELLS)
    result: list[int] = []
    for idx, cell in enumerate(board):
        if cell == 0:
            continue
        for nb in neighbors_table[idx]:
            if board[nb] == 0 and not seen[nb]:
                seen[nb] = 1
                result.append(nb)
    return result


def line_threat_score(board: list[int], idx: int, player: int) -> float:
    """Estimate local line strength gained by placing `player` at empty cell `idx`."""
    row, col = divmod(idx, SIZE)
    total = 0.0
    for dr, dc in DIRECTIONS:
        count = 1
        open_ends = 0
        for sign in (-1, 1):
            r = row + sign * dr
            c = col + sign * dc
            while 0 <= r < SIZE and 0 <= c < SIZE and board[r * SIZE + c] == player:
                count += 1
                r += sign * dr
                c += sign * dc
            if 0 <= r < SIZE and 0 <= c < SIZE and board[r * SIZE + c] == 0:
                open_ends += 1
        if count >= 5:
            total += 1_000_000.0
        elif count == 4:
            total += 50_000.0 if open_ends == 2 else (5_000.0 if open_ends == 1 else 0.0)
        elif count == 3:
            total += 1_500.0 if open_ends == 2 else (150.0 if open_ends == 1 else 0.0)
        elif count == 2:
            total += 80.0 if open_ends == 2 else (15.0 if open_ends == 1 else 0.0)
        elif open_ends == 2:
            total += 6.0
        elif open_ends == 1:
            total += 1.0
    return total
