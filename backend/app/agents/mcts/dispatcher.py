"""Dispatch public MCTS modes without changing experimental agents."""

from dataclasses import replace

from app.agents.base import AgentConfig, SearchResult
from app.agents.mcts.agent import MCTSAgent
from app.agents.mcts.policy_agent import CombinedMCTSAgent
from app.core.game import GameState


class MCTSDispatcher:

    def choose_move(
        self,
        state: GameState,
        config: AgentConfig,
    ) -> SearchResult:

        if config.rollout == 'combined':
            return CombinedMCTSAgent().choose_move(
                state,
                replace(
                    config,
                    rollout='heuristic',
                ),
            )

        if config.rollout in ('random', 'heuristic'):
            return MCTSAgent().choose_move(
                state,
                config,
            )

        raise ValueError(
            f'Unsupported MCTS mode: {config.rollout}'
        )