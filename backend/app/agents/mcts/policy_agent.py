"""Experimental MCTS variants; original agents remain unchanged."""

from math import isfinite
from random import Random

from app.agents.base import (
    AgentConfig,
    SearchResult,
)

from app.agents.mcts.agent import (
    _MCTSNode,
    _candidate_moves,
    _uct_select,
    _select_best_child,
)

from app.agents.mcts.board import (
    CELLS,
    has_five_at,
    to_flat,
)

from app.agents.mcts.tactical import (
    root_moves,
    tree_moves,
)

from app.agents.mcts.fast_rollout import (
    fast_rollout,
)

from app.core.game import (
    SIZE,
    GameState,
    other,
)


class FastRolloutMCTSAgent:

    tactical_expansion = False

    def candidates(
        self,
        board,
        stones,
        player,
        rng,
        root=False,
    ):
        if self.tactical_expansion:
            policy = (
                root_moves

                if root

                else tree_moves
            )

            return policy(
                board,
                player,
                rng,
            )

        return _candidate_moves(
            board,
            stones,
            player,
            False,
            rng,
        )

    def choose_move(
        self,
        state: GameState,
        config: AgentConfig,
    ) -> SearchResult:

        if (
            state.winner is not None
            or not state.legal_moves()
        ):
            raise ValueError('No legal moves')

        if (
            type(config.iterations) is not int

            or config.iterations < 1
        ):
            raise ValueError(
                'iterations must be >= 1'
            )

        if (
            not isfinite(config.c)

            or config.c <= 0
        ):
            raise ValueError(
                'c must be finite and > 0'
            )

        if config.rollout != 'heuristic':
            raise ValueError(
                'Fast rollout requires heuristic policy'
            )

        rng = Random(config.seed)

        board, stones = to_flat(state)

        root = _MCTSNode(
            None,
            None,

            other(state.to_move),

            state.to_move,

            None,

            self.candidates(
                board,
                stones,
                state.to_move,
                rng,
                root=True,
            ),
        )

        nodes = 1

        for _ in range(config.iterations):

            node = root

            sim = board.copy()

            count = stones

            # 1. Selection

            while (
                node.terminal_winner is None

                and not node.untried_moves

                and node.children
            ):
                node = _uct_select(
                    node,
                    config.c,
                    rng,
                )

                sim[node.move] = (
                    node.player_just_moved
                )

                count += 1

            # 2. Expansion

            if (
                node.terminal_winner is None

                and node.untried_moves
            ):
                idx = node.untried_moves.pop()

                player = node.to_move

                sim[idx] = player

                count += 1

                nxt = other(player)

                winner = (
                    player

                    if has_five_at(sim, idx)

                    else (
                        0

                        if count == CELLS

                        else None
                    )
                )

                child = _MCTSNode(
                    idx,
                    node,
                    player,
                    nxt,
                    winner,

                    self.candidates(
                        sim,
                        count,
                        nxt,
                        rng,
                    )

                    if winner is None

                    else [],
                )

                node.children.append(child)

                node = child

                nodes += 1

            # 3. Simulation

            winner = node.terminal_winner

            if winner is None:
                winner = fast_rollout(
                    sim,
                    node.to_move,
                    rng,
                )

            # 4. Backpropagation

            while node is not None:
                node.visits += 1

                node.wins += (
                    0.5

                    if winner == 0

                    else float(
                        winner
                        == node.player_just_moved
                    )
                )

                node = node.parent

        best = _select_best_child(
            root.children
        )

        return SearchResult(
            move=divmod(
                best.move,
                SIZE,
            ),

            nodes=nodes,

            iterations=config.iterations,

            value=best.wins / best.visits,
        )


class CombinedMCTSAgent(
    FastRolloutMCTSAgent
):
    tactical_expansion = True