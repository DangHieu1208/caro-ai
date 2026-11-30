"""MiniMax + Alpha-Beta. nodes không tính nút gốc."""

from app.agents.base import AgentConfig, SearchResult
from app.core.game import SIZE, GameState, Move, other

INF = float('inf')

# phải lớn hơn mọi điểm heuristic (tối đa khoảng 2,1 triệu)
WIN = 10**9

# điểm cửa sổ 5 ô theo số quân cùng màu
WEIGHTS = (0, 1, 10, 100, 1_000, 10_000)

# thưởng cho bên sắp đi, không có cái này thì depth 3 thua depth 2
TEMPO = 1.5


def _build_windows() -> tuple[tuple[int, ...], ...]:
    # ô (r, c) -> r * SIZE + c
    windows = []
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        for r in range(SIZE):
            for c in range(SIZE):
                end_r, end_c = r + 4 * dr, c + 4 * dc
                if 0 <= end_r < SIZE and 0 <= end_c < SIZE:
                    windows.append(tuple((r + i * dr) * SIZE + c + i * dc for i in range(5)))
    return tuple(windows)


WINDOWS = _build_windows()
WINDOWS_OF = tuple(
    tuple(i for i, window in enumerate(WINDOWS) if cell in window)
    for cell in range(SIZE * SIZE)
)

# gần tâm trước, dùng khi bằng điểm
CENTER_ORDER = tuple(sorted(
    range(SIZE * SIZE),
    key=lambda cell: ((cell // SIZE - SIZE // 2) ** 2 + (cell % SIZE - SIZE // 2) ** 2, cell),
))

# mã cửa sổ = số X + 6 * số O
STEP = (0, 1, 6)
FOUR = (0, 4, 24)
FIVE = (0, 5, 30)


def _build_tables() -> tuple[tuple[int, ...], tuple[int, ...], tuple[int, ...]]:
    x_scores, o_scores, urgencies = [0] * 36, [0] * 36, [0] * 36
    for x in range(6):
        for o in range(6 - x):
            code = x + 6 * o
            # có cả X và O thì bỏ, 0 điểm
            if o == 0:
                x_scores[code] = WEIGHTS[x]
            elif x == 0:
                o_scores[code] = WEIGHTS[o]
            # công + thủ
            if x + o < 5:
                if o == 0:
                    urgencies[code] += WEIGHTS[x + 1] - WEIGHTS[x]
                if x == 0:
                    urgencies[code] += WEIGHTS[o + 1] - WEIGHTS[o]
    return tuple(x_scores), tuple(o_scores), tuple(urgencies)


X_SCORE, O_SCORE, URGENCY = _build_tables()


class SearchBoard:
    """Bàn cờ có play/undo, điểm cập nhật theo từng nước."""

    __slots__ = ('cells', 'codes', 'empty', 'x_score', 'o_score', 'winner')

    def __init__(self, state: GameState) -> None:
        self.cells = [0] * (SIZE * SIZE)
        self.codes = [0] * len(WINDOWS)
        self.empty = SIZE * SIZE
        self.x_score = 0
        self.o_score = 0
        self.winner = 0  # 0 = chưa ai thắng
        for r, row in enumerate(state.board):
            for c, player in enumerate(row):
                if player:
                    self.play(r * SIZE + c, player)

    def play(self, cell: int, player: int) -> None:
        step, five, codes = STEP[player], FIVE[player], self.codes
        self.cells[cell] = player
        self.empty -= 1
        for i in WINDOWS_OF[cell]:
            old = codes[i]
            new = codes[i] = old + step
            self.x_score += X_SCORE[new] - X_SCORE[old]
            self.o_score += O_SCORE[new] - O_SCORE[old]
            if new == five:
                self.winner = player

    def undo(self, cell: int) -> None:
        step, codes = STEP[self.cells[cell]], self.codes
        self.cells[cell] = 0
        self.empty += 1
        self.winner = 0
        for i in WINDOWS_OF[cell]:
            old = codes[i]
            new = codes[i] = old - step
            self.x_score += X_SCORE[new] - X_SCORE[old]
            self.o_score += O_SCORE[new] - O_SCORE[old]

    def winning_cells(self, player: int) -> list[int]:
        """Các ô đi vào là thắng."""
        four, cells = FOUR[player], self.cells
        found = {
            next(cell for cell in WINDOWS[i] if not cells[cell])
            for i, code in enumerate(self.codes) if code == four
        }
        return [cell for cell in CENTER_ORDER if cell in found] if found else []

    def evaluate(self, me: int, to_move: int) -> float:
        x: float = self.x_score
        o: float = self.o_score
        if to_move == 1:
            x *= TEMPO
        else:
            o *= TEMPO
        return x - o if me == 1 else o - x


def candidates(board: SearchBoard, player: int, limit: int) -> list[int]:
    """Nước ứng viên đã sắp xếp, limit = 0 là lấy hết."""
    # thắng ngay và chặn thì luôn giữ, kể cả quá limit
    urgent = board.winning_cells(player)
    urgent += [cell for cell in board.winning_cells(other(player)) if cell not in urgent]

    cells, codes = board.cells, board.codes
    ranked = [
        (sum([URGENCY[codes[i]] for i in WINDOWS_OF[cell]]), cell)
        for cell in CENTER_ORDER if not cells[cell] and cell not in urgent
    ]
    ranked.sort(key=lambda item: -item[0])
    ordered = urgent + [cell for _, cell in ranked]
    return ordered[:max(limit, len(urgent))] if limit else ordered


class _Search:
    def __init__(self, board: SearchBoard, me: int, config: AgentConfig) -> None:
        self.board = board
        self.me = me
        self.limit = config.candidate_limit
        self.pruning = config.pruning
        self.nodes = 0
        self.cutoffs = 0

    def choose(self, depth: int) -> tuple[int, float]:
        board, me = self.board, self.me
        best_cell, best_value = -1, -INF
        alpha = -INF
        for cell in candidates(board, me, self.limit):
            board.play(cell, me)
            value = self.search(other(me), depth - 1, alpha, INF, 1)
            board.undo(cell)
            # không dùng >= vì nhánh bị cắt có thể trả về đúng bằng best_value
            if value > best_value:
                best_cell, best_value = cell, value
            if self.pruning:
                alpha = best_value
        return best_cell, best_value

    def search(self, player: int, depth: int, alpha: float, beta: float, ply: int) -> float:
        self.nodes += 1
        board, me = self.board, self.me
        if board.winner:
            # thắng sớm tốt hơn, thua muộn tốt hơn
            return WIN - ply if board.winner == me else -WIN + ply
        if not board.empty:
            return 0
        if depth == 0:
            return board.evaluate(me, player)

        opponent = other(player)
        maximizing = player == me
        best = -INF if maximizing else INF
        for cell in candidates(board, player, self.limit):
            board.play(cell, player)
            value = self.search(opponent, depth - 1, alpha, beta, ply + 1)
            board.undo(cell)
            if maximizing:
                best = max(best, value)
                if self.pruning:
                    alpha = max(alpha, best)
            else:
                best = min(best, value)
                if self.pruning:
                    beta = min(beta, best)
            if alpha >= beta:
                self.cutoffs += 1
                break
        return best


class MinimaxAgent:
    def choose_move(self, state: GameState, config: AgentConfig) -> SearchResult:
        if state.winner is not None:
            raise ValueError('No legal moves')
        if config.depth < 1:
            raise ValueError('depth must be at least 1')

        search = _Search(SearchBoard(state), state.to_move, config)
        cell, value = search.choose(config.depth)
        move: Move = divmod(cell, SIZE)
        return SearchResult(
            move=move,
            nodes=search.nodes,
            cutoffs=search.cutoffs,
            depth=config.depth,
            value=value,
        )
