import math
from random import Random
from app.agents.base import AgentConfig, SearchResult
from app.agents.mcts.board import (
    CELLS,
    CENTER_CELLS,
    NEIGHBORS_R1,
    has_five_at,
    nearby_empty,
    quick_tactical_score,
    to_flat,
)
from app.core.game import SIZE, GameState, other

HEURISTIC_BRANCH_LIMIT = 12
HEURISTIC_ROLLOUT_SAMPLE = 6


class _MCTSNode:
    __slots__ = (
        'move',
        'parent',
        'player_just_moved',
        'to_move',
        'terminal_winner',
        'untried_moves',
        'children',
        'visits',
        'wins',
    )

    def __init__(
        self,
        move: int | None,
        parent: '_MCTSNode | None',
        player_just_moved: int,
        to_move: int,
        terminal_winner: int | None,
        untried_moves: list[int],
    ) -> None:
        self.move = move
        self.parent = parent
        self.player_just_moved = player_just_moved
        self.to_move = to_move
        self.terminal_winner = terminal_winner
        self.untried_moves = untried_moves
        self.children: list[_MCTSNode] = []
        self.visits = 0
        self.wins = 0.0


def _uct_select(node: _MCTSNode, c: float, rng: Random) -> _MCTSNode:
    """Select child maximizing UCT; unvisited children get infinite priority."""
    log_parent = math.log(node.visits) if node.visits > 0 else 0.0
    best_score = -math.inf
    best_children: list[_MCTSNode] = []

    for child in node.children:
        if child.visits == 0:
            score = math.inf
        else:
            score = (child.wins / child.visits) + c * math.sqrt(log_parent / child.visits)
        if score > best_score:
            best_score = score
            best_children = [child]
        elif score == best_score:
            best_children.append(child)

    return best_children[0] if len(best_children) == 1 else rng.choice(best_children)


def _select_best_child(children: list[_MCTSNode]) -> _MCTSNode:
    """Select final root child by highest visit count N (tie-break by winrate, then cell index)."""
    return max(
        children,
        key=lambda ch: (ch.visits, ch.wins / ch.visits if ch.visits > 0 else 0.0, -(ch.move or 0)),
    )


def _rollout_random(board: list[int], to_move: int, rng: Random) -> int:
    """Uniform random playout until win or draw."""
    empty = [idx for idx, cell in enumerate(board) if cell == 0]
    rng.shuffle(empty)
    player = to_move
    for idx in empty:
        board[idx] = player
        if has_five_at(board, idx):
            return player
        player = other(player)
    return 0


def _pick_heuristic_move(board: list[int], frontier: list[int], player: int, rng: Random) -> int:
    """Pick immediate win, forced block, or single-pass tactical move from frontier."""
    opp = other(player)
    block_idx = -1
    for idx in frontier:
        board[idx] = player
        if has_five_at(board, idx):
            board[idx] = 0
            return idx
        if block_idx < 0:
            board[idx] = opp
            if has_five_at(board, idx):
                block_idx = idx
        board[idx] = 0

    if block_idx >= 0:
        return block_idx

    if rng.random() < 0.15:
        return rng.choice(frontier)

    n = len(frontier)
    sample = frontier if n <= HEURISTIC_ROLLOUT_SAMPLE else rng.sample(frontier, HEURISTIC_ROLLOUT_SAMPLE)
    best_idx = sample[0]
    best_score = -math.inf
    for idx in sample:
        s = quick_tactical_score(board, idx, player, opp)
        if s > best_score:
            best_score = s
            best_idx = idx
    return best_idx


def _rollout_heuristic(board: list[int], to_move: int, stones: int, rng: Random) -> int:
    """Tactical heuristic playout using an incrementally maintained R1 frontier list."""
    player = to_move
    cur_stones = stones

    frontier = nearby_empty(board, NEIGHBORS_R1)
    if not frontier:
        frontier = list(CENTER_CELLS)
    in_frontier = bytearray(CELLS)
    for idx in frontier:
        in_frontier[idx] = 1

    while cur_stones < CELLS:
        if not frontier:
            frontier = [idx for idx, cell in enumerate(board) if cell == 0]
            for idx in frontier:
                in_frontier[idx] = 1

        idx = _pick_heuristic_move(board, frontier, player, rng)
        board[idx] = player
        cur_stones += 1
        if has_five_at(board, idx):
            return player

        # O(1) swap-pop removal from frontier
        pos = frontier.index(idx)
        last = frontier.pop()
        if pos < len(frontier):
            frontier[pos] = last
        in_frontier[idx] = 0

        for nb in NEIGHBORS_R1[idx]:
            if board[nb] == 0 and not in_frontier[nb]:
                in_frontier[nb] = 1
                frontier.append(nb)

        player = other(player)
    return 0


def _candidate_moves(board: list[int], stones: int, to_move: int, use_heuristic: bool, rng: Random) -> list[int]:
    """Return candidate empty cells to expand (popped from the tail).

    Uses adjacent R1 cells when stones exist (always containing all immediate wins
    and forced blocks), or the 3x3 center region on an empty board.
    In heuristic mode, prunes to immediate wins/forced blocks and orders/caps
    remaining moves by tactical score so the tree searches deeper.
    """
    if stones == 0:
        moves = list(CENTER_CELLS)
    else:
        moves = nearby_empty(board, NEIGHBORS_R1)
        if not moves:
            moves = [idx for idx, cell in enumerate(board) if cell == 0]

    rng.shuffle(moves)
    if not use_heuristic:
        return moves

    opp = other(to_move)
    wins: list[int] = []
    blocks: list[int] = []
    scored_normal: list[tuple[float, int]] = []

    for idx in moves:
        board[idx] = to_move
        if has_five_at(board, idx):
            board[idx] = 0
            wins.append(idx)
            continue
        board[idx] = opp
        if has_five_at(board, idx):
            board[idx] = 0
            blocks.append(idx)
            continue
        board[idx] = 0
        scored_normal.append((quick_tactical_score(board, idx, to_move, opp), idx))

    if wins:
        return [wins[0]]
    if blocks:
        return blocks

    # Sort ascending so highest-scoring tactical moves sit at the tail and are popped first.
    scored_normal.sort(key=lambda item: item[0])
    if len(scored_normal) > HEURISTIC_BRANCH_LIMIT:
        scored_normal = scored_normal[-HEURISTIC_BRANCH_LIMIT:]
    return [idx for _, idx in scored_normal]


class MCTSAgent:
    """Monte Carlo Tree Search (UCT) agent for 9x9 Caro.

    Phases: Selection (UCT with infinite priority for unvisited nodes), Expansion,
    Simulation (`random` baseline or `heuristic` tactical rollout), Backpropagation.
    Reward convention: each node stores accumulated rewards from the perspective
    of `player_just_moved` (1.0 = win, 0.5 = draw, 0.0 = loss).
    Final move selection: root child with the highest visit count `N`.
    Node count convention: `SearchResult.nodes` counts total tree nodes created
    (1 for root + 1 per expanded child), distinct from `SearchResult.iterations`.
    """

    def choose_move(self, state: GameState, config: AgentConfig) -> SearchResult:
        if state.winner is not None or not state.legal_moves():
            raise ValueError('No legal moves')
        if config.iterations < 1:
            raise ValueError('iterations must be >= 1')
        if config.c <= 0:
            raise ValueError('c must be > 0')
        if config.rollout not in ('random', 'heuristic'):
            raise ValueError(f'Unsupported rollout policy: {config.rollout}')

        use_heuristic = config.rollout == 'heuristic'
        rng = Random(config.seed)
        root_board, root_stones = to_flat(state)
        root_untried = _candidate_moves(root_board, root_stones, state.to_move, use_heuristic, rng)

        root = _MCTSNode(
            move=None,
            parent=None,
            player_just_moved=other(state.to_move),
            to_move=state.to_move,
            terminal_winner=None,
            untried_moves=root_untried,
        )
        tree_nodes = 1

        for _ in range(config.iterations):
            node = root
            sim_board = root_board.copy()
            sim_stones = root_stones

            # 1. Selection
            while node.terminal_winner is None and not node.untried_moves and node.children:
                node = _uct_select(node, config.c, rng)
                sim_board[node.move] = node.player_just_moved
                sim_stones += 1

            # 2. Expansion
            if node.terminal_winner is None and node.untried_moves:
                move_idx = node.untried_moves.pop()
                mover = node.to_move
                sim_board[move_idx] = mover
                sim_stones += 1

                if has_five_at(sim_board, move_idx):
                    term_winner: int | None = mover
                    child_untried: list[int] = []
                elif sim_stones == CELLS:
                    term_winner = 0
                    child_untried = []
                else:
                    term_winner = None
                    child_untried = _candidate_moves(
                        sim_board, sim_stones, other(mover), use_heuristic, rng
                    )

                child = _MCTSNode(
                    move=move_idx,
                    parent=node,
                    player_just_moved=mover,
                    to_move=other(mover),
                    terminal_winner=term_winner,
                    untried_moves=child_untried,
                )
                node.children.append(child)
                tree_nodes += 1
                node = child

            # 3. Simulation
            if node.terminal_winner is not None:
                winner = node.terminal_winner
            elif not use_heuristic:
                winner = _rollout_random(sim_board, node.to_move, rng)
            else:
                winner = _rollout_heuristic(sim_board, node.to_move, sim_stones, rng)

            # 4. Backpropagation
            cur: _MCTSNode | None = node
            while cur is not None:
                cur.visits += 1
                if winner == 0:
                    cur.wins += 0.5
                elif winner == cur.player_just_moved:
                    cur.wins += 1.0
                cur = cur.parent

        best_child = _select_best_child(root.children)
        best_value = best_child.wins / best_child.visits if best_child.visits > 0 else 0.0

        return SearchResult(
            move=divmod(best_child.move, SIZE),
            nodes=tree_nodes,
            iterations=config.iterations,
            value=best_value,
        )
