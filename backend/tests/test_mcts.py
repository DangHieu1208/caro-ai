import random
from random import Random
import pytest
from app.agents.base import AgentConfig
from app.agents.mcts.agent import MCTSAgent, _MCTSNode, _select_best_child, _uct_select
from app.agents.mcts.board import has_five_at
from app.core.game import SIZE, GameState, has_five


def _state_from_rows(rows: list[list[int]]) -> GameState:
    return GameState.from_board(rows)


def test_mcts_board_has_five_matches_core():
    rng = Random(123)
    for _ in range(50):
        grid = [[rng.choice((0, 1, 2)) for _ in range(SIZE)] for _ in range(SIZE)]
        board_tuple = tuple(tuple(r) for r in grid)
        flat = [cell for row in grid for cell in row]
        for r in range(SIZE):
            for c in range(SIZE):
                assert has_five_at(flat, r * SIZE + c) == has_five(board_tuple, r, c)


@pytest.mark.parametrize('budget', [100, 300, 500])
@pytest.mark.parametrize('rollout', ['random', 'heuristic'])
def test_mcts_budgets_and_valid_result(budget: int, rollout: str):
    s = GameState.initial().play((4, 4)).play((4, 5)).play((3, 4))
    snapshot = s.board
    res = MCTSAgent().choose_move(s, AgentConfig(iterations=budget, c=1.4, seed=42, rollout=rollout))
    assert res.move in s.legal_moves()
    assert res.iterations == budget
    assert res.nodes is not None and 2 <= res.nodes <= budget + 1
    assert res.cutoffs is None and res.depth is None
    assert res.value is not None and 0.0 <= res.value <= 1.0
    assert s.board == snapshot


@pytest.mark.parametrize('c_val', [0.5, 1.0, 1.4, 2.0])
def test_mcts_exploration_constants(c_val: float):
    s = GameState.initial().play((4, 4)).play((4, 5))
    res = MCTSAgent().choose_move(s, AgentConfig(iterations=100, c=c_val, seed=7, rollout='random'))
    assert res.move in s.legal_moves()
    assert res.iterations == 100


def test_mcts_empty_board_legal_and_centered():
    s = GameState.initial()
    res = MCTSAgent().choose_move(s, AgentConfig(iterations=100, c=1.4, seed=42))
    assert res.move in s.legal_moves()
    r, c = res.move
    assert 3 <= r <= 5 and 3 <= c <= 5


@pytest.mark.parametrize('rollout', ['random', 'heuristic'])
def test_mcts_seed_reproducibility_and_isolated_rng(rollout: str):
    s = GameState.initial().play((4, 4)).play((3, 3))
    agent = MCTSAgent()
    cfg = AgentConfig(iterations=150, c=1.4, seed=99, rollout=rollout)
    random.seed(777)
    before = random.getstate()
    r1 = agent.choose_move(s, cfg)
    after = random.getstate()
    assert before == after
    assert r1 == agent.choose_move(s, cfg)


def test_mcts_unvisited_node_prioritized_in_uct():
    parent = _MCTSNode(move=None, parent=None, player_just_moved=2, to_move=1, terminal_winner=None, untried_moves=[])
    parent.visits = 10
    visited = _MCTSNode(move=0, parent=parent, player_just_moved=1, to_move=2, terminal_winner=None, untried_moves=[])
    visited.visits = 10
    visited.wins = 10.0
    unvisited = _MCTSNode(move=1, parent=parent, player_just_moved=1, to_move=2, terminal_winner=None, untried_moves=[])
    unvisited.visits = 0
    parent.children = [visited, unvisited]

    chosen = _uct_select(parent, c=1.4, rng=Random(1))
    assert chosen is unvisited


def test_mcts_final_choice_uses_visit_count():
    # Child A has higher winrate (1.0) with 2 visits; Child B has lower winrate (0.7) with 20 visits.
    # Final move selection must pick Child B (highest visit count N).
    child_a = _MCTSNode(move=0, parent=None, player_just_moved=1, to_move=2, terminal_winner=None, untried_moves=[])
    child_a.visits = 2
    child_a.wins = 2.0
    child_b = _MCTSNode(move=1, parent=None, player_just_moved=1, to_move=2, terminal_winner=None, untried_moves=[])
    child_b.visits = 20
    child_b.wins = 14.0

    assert _select_best_child([child_a, child_b]) is child_b


def test_mcts_win_draw_loss_outcomes():
    # 1. Draw: 1 empty cell left on a no-5 draw pattern -> value == 0.5
    b = [[1 if (r + 2 * c) % 4 < 2 else 2 for c in range(SIZE)] for r in range(SIZE)]
    assert _state_from_rows(b).winner == 0
    b_draw = [row[:] for row in b]
    b_draw[0][0] = 0
    s_draw = _state_from_rows(b_draw)
    res_draw = MCTSAgent().choose_move(s_draw, AgentConfig(iterations=50, c=1.4, seed=7))
    assert res_draw.move == (0, 0)
    assert res_draw.value == 0.5

    # 2. Win: immediate 5-in-a-row on a mid-game board -> value == 1.0
    s_win = GameState.initial()
    for mv_x, mv_o in [((4, 0), (0, 0)), ((4, 1), (0, 1)), ((4, 2), (0, 2)), ((4, 3), (0, 3))]:
        s_win = s_win.play(mv_x).play(mv_o)
    res_win = MCTSAgent().choose_move(s_win, AgentConfig(iterations=300, c=1.4, seed=42, rollout='random'))
    assert res_win.move == (4, 4)
    assert res_win.value == 1.0

    # 3. Loss: 2 empty cells left ((7,5) and (8,5)) where O is to move (40 X, 39 O),
    # X threatens 5 on both rows 7 and 8 while O only reaches 4 on either -> forced loss (value == 0.0)
    b3 = [row[:] for row in b]
    b3[7] = [2, 1, 1, 1, 1, 0, 2, 2, 2]
    b3[8] = [2, 1, 1, 1, 1, 0, 2, 2, 2]
    s_loss = _state_from_rows(b3)
    assert s_loss.to_move == 2 and s_loss.winner is None
    res_loss = MCTSAgent().choose_move(s_loss, AgentConfig(iterations=50, c=1.4, seed=7))
    assert res_loss.move in {(7, 5), (8, 5)}
    assert res_loss.value == 0.0


def test_mcts_heuristic_rollout_tactical():
    # 1. Immediate win
    s_win = GameState.initial()
    for mv_x, mv_o in [((4, 0), (0, 0)), ((4, 1), (0, 1)), ((4, 2), (0, 2)), ((4, 3), (0, 3))]:
        s_win = s_win.play(mv_x).play(mv_o)
    res_win = MCTSAgent().choose_move(s_win, AgentConfig(iterations=100, c=1.4, seed=11, rollout='heuristic'))
    assert res_win.move == (4, 4)
    assert res_win.value == 1.0

    # 2. Forced block: single-ended 4-in-a-row for O at (1,1)..(1,4) blocked at (1,0); X must block (1,5)
    b = [[0] * SIZE for _ in range(SIZE)]
    b[1][0] = 1
    b[1][1] = 2; b[1][2] = 2; b[1][3] = 2; b[1][4] = 2
    b[4][4] = 1; b[5][5] = 1; b[6][6] = 1
    s_block = _state_from_rows(b)
    res_block = MCTSAgent().choose_move(s_block, AgentConfig(iterations=200, c=1.4, seed=11, rollout='heuristic'))
    assert res_block.move == (1, 5)

    # 3. Open-3 defense: O has open 3 at (4,3),(4,4),(4,5), X has scattered stones -> X blocks (4,2) or (4,6)
    s_open3 = (
        GameState.initial()
        .play((0, 0)).play((4, 3))
        .play((0, 8)).play((4, 4))
        .play((8, 0)).play((4, 5))
    )
    res_open3 = MCTSAgent().choose_move(s_open3, AgentConfig(iterations=200, c=1.4, seed=11, rollout='heuristic'))
    assert res_open3.move in {(4, 2), (4, 6)}


def test_mcts_refuses_terminal_and_invalid_config():
    s = GameState.initial()
    for col in range(4):
        s = s.play((4, col)).play((0, col))
    s = s.play((4, 4))
    with pytest.raises(ValueError):
        MCTSAgent().choose_move(s, AgentConfig(iterations=100))

    draw_board = [[1 if (r + 2 * c) % 4 < 2 else 2 for c in range(SIZE)] for r in range(SIZE)]
    with pytest.raises(ValueError):
        MCTSAgent().choose_move(_state_from_rows(draw_board), AgentConfig(iterations=100))

    ongoing = GameState.initial()
    with pytest.raises(ValueError):
        MCTSAgent().choose_move(ongoing, AgentConfig(iterations=0))
    with pytest.raises(ValueError):
        MCTSAgent().choose_move(ongoing, AgentConfig(c=0.0))
    with pytest.raises(ValueError):
        MCTSAgent().choose_move(ongoing, AgentConfig(rollout='invalid'))
