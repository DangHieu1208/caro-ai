import {
    afterEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest'

import {
    formatAgentName,
    formatIterations,
    getMove,
    mctsIterations,
    mctsModeNames,
    type MCTSMode,
} from '@/lib/api'

import {
    createCompetitor,
} from '@/lib/experimentApi'

import {
    competitorName,
    competitorDescription,
} from '@/lib/experimentAnalysis'

import {
    initialGame,
} from '@/lib/game'

afterEach(() => {
    vi.unstubAllGlobals()
})

const modes: MCTSMode[] = [
    'random',
    'heuristic',
    'combined',
]

describe('MCTS frontend integration', () => {
    it('keeps baseline for experiment defaults', () => {
        const competitor = createCompetitor('mcts')

        expect(competitor.config.rollout).toBe('random')
        expect(competitor.config.iterations).toBe(300)
        expect(competitor.config.c).toBe(1.4)
    })

    it('supports all measured iteration budgets', () => {
        expect(mctsIterations).toEqual(
            expect.arrayContaining([
                100,
                150,
                200,
                300,
            ]),
        )

        expect(formatIterations(100)).toContain('Fast')
        expect(formatIterations(150)).toContain('Balanced')
        expect(formatIterations(300)).toContain('Strong')
    })

    it.each(modes)(
        'distinguishes mode %s in statistics',
        (mode) => {
            const competitor = createCompetitor('mcts')

            competitor.config.rollout = mode

            expect(
                competitorName(competitor),
            ).toContain(
                mctsModeNames[mode],
            )

            expect(
                competitorDescription(competitor),
            ).toContain(
                `rollout=${mode}`,
            )
        },
    )

    it('uses different labels for baseline and combined', () => {
        const baseline = createCompetitor('mcts')
        const combined = createCompetitor('mcts')

        combined.config.rollout = 'combined'

        expect(
            competitorName(baseline),
        ).not.toBe(
            competitorName(combined),
        )
    })

    it('preserves MiniMax naming', () => {
        const competitor = createCompetitor('minimax')

        expect(
            formatAgentName(
                competitor.algorithm,
                competitor.config,
            ),
        ).toBe(
            'MiniMax + Alpha-Beta',
        )

        competitor.config.pruning = false

        expect(
            formatAgentName(
                competitor.algorithm,
                competitor.config,
            ),
        ).toBe(
            'MiniMax thuần',
        )
    })

    it.each(modes)(
        'sends mode %s to the backend unchanged',
        async (mode) => {
            const game = initialGame()

            const competitor = createCompetitor('mcts')

            competitor.config.rollout = mode
            competitor.config.iterations = 150

            const fetchMock = vi.fn(
                async (
                    _url: string,
                    _options?: RequestInit,
                ) => new Response(
                    JSON.stringify({
                        move: [4, 4],

                        board: game.board,

                        to_move: 2,
                        winner: null,

                        metrics: {
                            elapsed_ms: 50,
                            nodes: 151,
                            cutoffs: null,
                            iterations: 150,
                            depth: null,
                            value: 0.5,
                        },
                    }),
                    {
                        status: 200,

                        headers: {
                            'Content-Type': 'application/json',
                        },
                    },
                ),
            )

            vi.stubGlobal(
                'fetch',
                fetchMock,
            )

            const controller = new AbortController()

            await getMove(
                game,
                competitor.algorithm,
                competitor.config,
                controller.signal,
            )

            expect(fetchMock).toHaveBeenCalledTimes(1)

            const [url, request] =
                fetchMock.mock.calls[0]

            expect(url).toBe('/api/move')

            expect(request?.method).toBe('POST')

            const payload = JSON.parse(
                String(request?.body),
            )

            expect(payload.algorithm).toBe('mcts')
            expect(payload.config.rollout).toBe(mode)
            expect(payload.config.iterations).toBe(150)
            expect(payload.config.c).toBe(1.4)
        },
    )
})