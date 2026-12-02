from dataclasses import replace
from math import isfinite
from random import Random

import pytest

from app.agents.base import AgentConfig
from app.agents.minimax.agent import (
    TEMPO, WEIGHTS, WIN, WINDOWS, MinimaxAgent, SearchBoard, candidates,
)
from app.core.game import SIZE, GameState


def make_state(x=(), o=()):
    board = [[0] * SIZE for _ in range(SIZE)]
    for r, c in x:
        board[r][c] = 1
    for r, c in o:
        board[r][c] = 2
    return GameState.from_board(board)


def random_state(seed, plies):
    rng = Random(seed)
    while True:
        state = GameState.initial()
        for _ in range(plies):
            if state.winner is not None:
                break
            state = state.play(rng.choice(state.legal_moves()))
        if state.winner is None:
            return state


def choose(state, **config):
    return MinimaxAgent().choose_move(state, AgentConfig(**config))


def naive_evaluate(state, me, to_move):
    # chấm lại từ đầu để so với SearchBoard
    total = 0
    my_tempo, their_tempo = (TEMPO, 1) if to_move == me else (1, TEMPO)
    for window in WINDOWS:
        stones = [state.board[cell // SIZE][cell % SIZE] for cell in window]
        mine, theirs = stones.count(me), stones.count(3 - me)
        if mine and not theirs:
            total += my_tempo * WEIGHTS[mine]
        elif theirs and not mine:
            total -= their_tempo * WEIGHTS[theirs]
    return total


def naive_minimax(state, me, depth, ply=0):
    # bản đơn giản để đối chiếu kết quả
    if state.winner is not None:
        if state.winner == 0:
            return 0
        return WIN - ply if state.winner == me else -WIN + ply
    if depth == 0:
        return naive_evaluate(state, me, state.to_move)
    values = [naive_minimax(state.play(m), me, depth - 1, ply + 1) for m in state.legal_moves()]
    return max(values) if state.to_move == me else min(values)


FOUR_EACH = make_state(x=[(4, c) for c in range(4)], o=[(0, c) for c in range(4)])
MUST_BLOCK = make_state(x=[(8, 0), (8, 2), (8, 4), (6, 6)], o=[(0, c) for c in range(4)])
POSITIONS = [random_state(seed, 6 + seed % 5) for seed in range(20)]


def test_window_count():
    assert len(WINDOWS) == len(set(WINDOWS)) == 140


@pytest.mark.parametrize('seed', range(30))
def test_board_matches_game_state_until_the_end(seed):
    rng = Random(seed)
    state = GameState.initial()
    board = SearchBoard(state)
    while state.winner is None:
        move = rng.choice(state.legal_moves())
        board.play(move[0] * SIZE + move[1], state.to_move)
        state = state.play(move)
        assert board.cells == [cell for row in state.board for cell in row]
        assert board.winner == (state.winner or 0)
        assert (board.empty == 0) == all(all(row) for row in state.board)
        if state.winner is None:
            for me in (1, 2):
                for to_move in (1, 2):
                    assert board.evaluate(me, to_move) == naive_evaluate(state, me, to_move)


@pytest.mark.parametrize('seed', range(10))
def test_undo_restores_everything(seed):
    state = random_state(seed, 12)
    board = SearchBoard(state)
    before = (board.cells[:], board.codes[:], board.empty, board.x_score, board.o_score, board.winner)
    for r, c in state.legal_moves():
        board.play(r * SIZE + c, state.to_move)
        board.undo(r * SIZE + c)
        after = (board.cells, board.codes, board.empty, board.x_score, board.o_score, board.winner)
        assert after == before


def test_undo_clears_a_win():
    board = SearchBoard(FOUR_EACH)
    board.play(4 * SIZE + 4, 1)
    assert board.winner == 1
    board.undo(4 * SIZE + 4)
    assert board.winner == 0


@pytest.mark.parametrize('state', POSITIONS)
def test_evaluation_is_symmetric(state):
    board = SearchBoard(state)
    for to_move in (1, 2):
        assert board.evaluate(1, to_move) == -board.evaluate(2, to_move)


@pytest.mark.parametrize('state', POSITIONS)
def test_side_to_move_has_the_advantage(state):
    board = SearchBoard(state)
    assert board.evaluate(1, 1) > board.evaluate(1, 2)


def test_dead_window_scores_nothing_and_open_three_beats_blocked_three():
    o_far = [(8, 0), (8, 8)]
    open_three = make_state(x=[(4, 3), (4, 4), (4, 5)], o=o_far)
    blocked = make_state(x=[(4, 3), (4, 4), (4, 5)], o=[(4, 2), (8, 8)])
    assert SearchBoard(open_three).evaluate(1, 2) > SearchBoard(blocked).evaluate(1, 2)


@pytest.mark.parametrize('pruning', [True, False])
@pytest.mark.parametrize('limit', [1, 10])
@pytest.mark.parametrize('depth', [1, 2, 3])
def test_wins_now_instead_of_blocking(depth, limit, pruning):
    result = choose(FOUR_EACH, depth=depth, candidate_limit=limit, pruning=pruning)
    assert result.move == (4, 4) and result.value == WIN - 1


@pytest.mark.parametrize('pruning', [True, False])
@pytest.mark.parametrize('limit', [1, 10])
@pytest.mark.parametrize('depth', [2, 3, 4])  # depth 1 chưa thấy nước đáp
def test_blocks_forced_threat(depth, limit, pruning):
    result = choose(MUST_BLOCK, depth=depth, candidate_limit=limit, pruning=pruning)
    assert result.move == (0, 4)


def test_unlimited_also_wins_and_blocks():
    assert choose(FOUR_EACH, depth=1, candidate_limit=0).move == (4, 4)
    assert choose(MUST_BLOCK, depth=2, candidate_limit=0).move == (0, 4)


def test_works_for_player_o():
    state = make_state(x=[(4, 0), (4, 1), (4, 2), (4, 3), (8, 8)], o=[(0, c) for c in range(4)])
    assert state.to_move == 2
    result = choose(state, depth=2)
    assert result.move == (0, 4) and result.value == WIN - 1


def test_fills_a_gap_to_win():
    state = make_state(x=[(2, 2), (3, 3), (5, 5), (6, 6)], o=[(0, 8), (1, 8), (2, 8), (8, 0)])
    assert choose(state, depth=2).move == (4, 4)


def test_all_blocks_are_kept_beyond_the_limit():
    # O có bốn mở, hai ô chặn
    state = make_state(x=[(8, 0), (8, 2), (8, 4), (6, 8)], o=[(4, c) for c in range(2, 6)])
    cells = candidates(SearchBoard(state), 1, 1)
    assert {divmod(cell, SIZE) for cell in cells} == {(4, 1), (4, 6)}
    assert choose(state, depth=2, candidate_limit=1).value == -WIN + 2


def test_urgent_cells_come_first_and_the_rest_fills_the_limit():
    cells = [divmod(cell, SIZE) for cell in candidates(SearchBoard(FOUR_EACH), 1, 10)]
    assert cells[:2] == [(4, 4), (0, 4)]
    assert len(cells) == len(set(cells)) == 10


def test_finds_forced_win_in_three_plies():
    # ba mở -> bốn mở -> thắng
    state = make_state(x=[(4, 3), (4, 4), (4, 5)], o=[(0, 0), (0, 8), (8, 0)])
    result = choose(state, depth=3)
    assert result.move in {(4, 2), (4, 6)} and result.value == WIN - 3


def test_last_cell_is_a_draw():
    board = [[1 if (r + 2 * c) % 4 < 2 else 2 for c in range(SIZE)] for r in range(SIZE)]
    assert board[4][4] == 1
    board[4][4] = 0
    result = choose(GameState.from_board(board), depth=4)
    assert result.move == (4, 4) and result.value == 0 and result.nodes == 1


def test_terminal_state_is_rejected():
    with pytest.raises(ValueError):
        choose(FOUR_EACH.play((4, 4)))


def test_depth_must_be_positive():
    with pytest.raises(ValueError):
        choose(GameState.initial(), depth=0)


def test_opens_in_the_center():
    assert choose(GameState.initial(), depth=2).move == (4, 4)


def test_unlimited_considers_every_empty_cell():
    state = random_state(3, 8)
    cells = candidates(SearchBoard(state), state.to_move, 0)
    assert sorted(divmod(cell, SIZE) for cell in cells) == state.legal_moves()


@pytest.mark.parametrize('state', POSITIONS)
def test_result_is_legal_complete_and_input_untouched(state):
    before = GameState(tuple(tuple(row) for row in state.board), state.to_move, state.winner)
    result = choose(state, depth=2)
    assert state == before
    assert type(result.move) is tuple and result.move in state.legal_moves()
    assert all(type(getattr(result, key)) is int for key in ('nodes', 'cutoffs', 'depth'))
    assert result.depth == 2 and isfinite(result.value) and result.iterations is None


@pytest.mark.parametrize('limit', [5, 10])
@pytest.mark.parametrize('depth', [1, 2, 3])
@pytest.mark.parametrize('state', POSITIONS)
def test_pruning_keeps_move_and_value(state, depth, limit):
    config = AgentConfig(depth=depth, candidate_limit=limit, pruning=False)
    plain = MinimaxAgent().choose_move(state, config)
    pruned = MinimaxAgent().choose_move(state, replace(config, pruning=True))
    assert (pruned.move, pruned.value) == (plain.move, plain.value)
    assert pruned.nodes <= plain.nodes and plain.cutoffs == 0


@pytest.mark.parametrize('pruning', [True, False])
def test_equal_moves_pick_the_first_candidate(pruning):
    # O có bốn mở, X đi đâu cũng thua nên các nước bằng điểm
    state = make_state(x=[(8, 0), (8, 2), (8, 4), (6, 8)], o=[(4, c) for c in range(2, 6)])
    first = candidates(SearchBoard(state), 1, 10)[0]
    result = choose(state, depth=2, candidate_limit=10, pruning=pruning)
    assert result.value == -WIN + 2 and result.move == divmod(first, SIZE)


def test_pruning_actually_cuts():
    state = POSITIONS[0]
    plain = choose(state, depth=3, pruning=False)
    pruned = choose(state, depth=3, pruning=True)
    assert pruned.cutoffs > 0 and pruned.nodes < plain.nodes


@pytest.mark.parametrize('seed', range(5))
@pytest.mark.parametrize('pruning', [True, False])
def test_matches_naive_minimax_early_game(seed, pruning):
    state = random_state(seed, 10)
    result = choose(state, depth=2, candidate_limit=0, pruning=pruning)
    assert result.value == naive_minimax(state, state.to_move, 2)
    if not pruning:
        assert result.nodes == 71 + 71 * 70


@pytest.mark.parametrize('seed', range(5))
@pytest.mark.parametrize('pruning', [True, False])
def test_matches_naive_minimax_to_the_end_of_the_game(seed, pruning):
    # còn 6 ô trống, depth 6 là duyệt hết
    state = random_state(seed, SIZE * SIZE - 6)
    result = choose(state, depth=6, candidate_limit=0, pruning=pruning)
    assert result.value == naive_minimax(state, state.to_move, 6)


def test_repeatable_and_ignores_seed():
    state = POSITIONS[1]
    first = choose(state, depth=3, seed=1)
    assert first == choose(state, depth=3, seed=1) == choose(state, depth=3, seed=2)
