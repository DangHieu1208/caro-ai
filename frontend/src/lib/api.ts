import type { Game, Move } from './game'

export type Algorithm =
    | 'random'
    | 'minimax'
    | 'mcts'

export type MCTSMode =
    | 'random'
    | 'heuristic'
    | 'combined'

export type Config = {
  depth: number
  candidate_limit: number
  pruning: boolean
  iterations: number
  c: number
  rollout: MCTSMode
}

export type Metrics = {
  elapsed_ms: number
  nodes: number | null
  cutoffs: number | null
  iterations: number | null
  depth: number | null
  value: number | null
}

export type AgentStatus = {
  id: Algorithm
  ready: boolean
}

export type MoveResponse = Game & {
  move: Move
  metrics: Metrics
}

export const names: Record<Algorithm, string> = {
  random: 'Random',
  minimax: 'MiniMax + Alpha-Beta',
  mcts: 'MCTS + UCT',
}

export const mctsModeNames: Record<MCTSMode, string> = {
  random: 'V1 – Random Baseline',
  heuristic: 'V1 – Heuristic',
  combined: 'V3 – Optimized Combined',
}

export const mctsIterations = [
  100,
  150,
  200,
  300,
  500,
  1000,
  3000,
]

export function formatIterations(value: number): string {
  switch (value) {
    case 100:
      return '100 – Fast'

    case 150:
      return '150 – Balanced'

    case 300:
      return '300 – Strong'

    default:
      return String(value)
  }
}

export function formatAgentName(
    algorithm: Algorithm,
    config: Config,
): string {
  if (algorithm === 'minimax' && !config.pruning) {
    return 'MiniMax thuần'
  }

  if (algorithm === 'mcts') {
    return `MCTS + UCT (${mctsModeNames[config.rollout]})`
  }

  return names[algorithm]
}

export async function getAgents(): Promise<AgentStatus[]> {
  const response = await fetch('/api/agents')

  if (!response.ok) {
    throw new Error(
        'Không kết nối được backend',
    )
  }

  return response.json()
}

export async function getMove(
    game: Game,
    algorithm: Algorithm,
    config: Config,
    signal: AbortSignal,
): Promise<MoveResponse> {
  const response = await fetch('/api/move', {
    method: 'POST',

    headers: {
      'Content-Type': 'application/json',
    },

    body: JSON.stringify({
      board: game.board,
      player: game.to_move,
      algorithm,
      config,
    }),

    signal,
  })

  if (!response.ok) {
    const body = await response
        .json()
        .catch(() => ({}))

    throw new Error(
        typeof body.detail === 'string'
            ? body.detail
            : `API lỗi ${response.status}`,
    )
  }

  return response.json()
}