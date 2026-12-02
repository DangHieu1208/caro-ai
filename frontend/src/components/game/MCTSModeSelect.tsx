import { Select } from '@/components/ui/select'

import {
    mctsModeNames,
    type MCTSMode,
} from '@/lib/api'

interface MCTSModeSelectProps {
    value: MCTSMode
    disabled?: boolean
    onChange: (value: MCTSMode) => void
}

const modes: MCTSMode[] = [
    'random',
    'heuristic',
    'combined',
]

const descriptions: Record<MCTSMode, string> = {
    random:
        'MCTS nguyên bản với Random rollout. ' +
        'Dùng làm baseline thực nghiệm.',

    heuristic:
        'Phiên bản heuristic ban đầu của nhóm. ' +
        'Kết hợp heuristic expansion và rollout.',

    combined:
        'Tactical Expansion kết hợp Fast Tactical Rollout. ' +
        'Phiên bản đã tối ưu và kiểm chứng.',
}

export function MCTSModeSelect({
                                   value,
                                   disabled = false,
                                   onChange,
                               }: MCTSModeSelectProps) {
    return (
        <div className="space-y-2">
            <p className="text-xs font-medium">
                Biến thể MCTS
            </p>

            <Select
                label="Biến thể MCTS"
                value={value}
                disabled={disabled}

                options={modes.map((mode) => ({
                    value: mode,
                    label: mctsModeNames[mode],
                }))}

                onValueChange={(next) => {
                    const mode = modes.find(
                        (item) => item === next,
                    )

                    if (mode) {
                        onChange(mode)
                    }
                }}
            />

            <div className="rounded-md bg-muted p-2.5">
                <p className="text-[11px] leading-relaxed text-muted-foreground">
                    {descriptions[value]}
                </p>
            </div>

            {value === 'heuristic' && (
                <p className="text-[11px] leading-relaxed text-amber-700">
                    Phiên bản này có thể sử dụng nhiều thời gian
                    tính toán hơn Combined.
                </p>
            )}

            {value === 'combined' && (
                <p className="text-[11px] leading-relaxed text-muted-foreground">
                    Cấu hình khuyến nghị: 300 iterations, c = 1.4.
                </p>
            )}
        </div>
    )
}