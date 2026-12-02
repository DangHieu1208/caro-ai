# Hợp đồng thuật toán và Backend

## 1. Trạng thái trò chơi

GameState là dataclass bất biến.

Board là tuple 9×9:

- 0: ô trống.
- 1: X.
- 2: O.

Tọa độ (row, col) bắt đầu từ 0.

X đi trước.

state.to_move là người chơi đang đến lượt.

Winner:

- None: đang chơi.
- 0: hòa.
- 1 hoặc 2: người thắng.

Kiểm tra winner is not None,
không sử dụng truthiness vì 0 là hòa.

- state.legal_moves() trả về các ô hợp lệ,
  rỗng nếu terminal.
- state.play(move) trả về trạng thái mới.
- has_five(board, row, col) kiểm tra ít nhất
  năm quân liên tiếp qua ô vừa đi.

Không áp dụng luật chặn hai đầu.

Các Agent có thể sử dụng biểu diễn nội bộ riêng
nhưng phải bảo toàn luật và trạng thái đầu vào.

## 2. Agent Interface

```python
class Agent(Protocol):
    def choose_move(
        self,
        state: GameState,
        config: AgentConfig,
    ) -> SearchResult:
        ...
```

Tất cả Agent sử dụng chung AgentConfig
và SearchResult.

Yêu cầu:

- Trả về nước đi hợp lệ khi non-terminal.
- Từ chối chọn nước khi terminal.
- Không sửa GameState đầu vào.
- Không gọi HTTP từ thuật toán.
- Không phụ thuộc UI.
- Không giữ global mutable search state.
- Chỉ số không áp dụng được trả về None.

Server đo elapsed_ms bằng perf_counter,
không bao gồm thời gian mạng.

## 3. MiniMax

Các cấu hình:

- depth.
- candidate_limit.
- pruning.

Candidate limit bằng 0 nghĩa là không giới hạn.

Pruning bằng False sử dụng MiniMax thuần.

Metrics:

- nodes.
- cutoffs.
- depth.
- value.

Nodes không tính root.

Khi đối chiếu Alpha-Beta bật/tắt, giữ nguyên
heuristic, thứ tự và tập ứng viên.

## 4. MCTS

Các cấu hình:

- iterations.
- c.
- seed.
- rollout.

MCTS thực hiện:

1. Selection.
2. Expansion.
3. Simulation.
4. Backpropagation.

Selection sử dụng UCT.

Node chưa thăm có độ ưu tiên vô hạn.

Phần thưởng được lưu theo góc nhìn
người chơi vừa thực hiện nước đi:

- Win: 1.0.
- Draw: 0.5.
- Loss: 0.0.

Nước đi cuối cùng được chọn theo visit count.

MCTS sử dụng RNG cục bộ cho từng lần tìm kiếm.

Cùng seed và cấu hình cho phép tái lập
quá trình tìm kiếm trong môi trường tương ứng.

Không cam kết thời gian thực thi giống nhau.

Metrics:

- iterations: số vòng lặp thực hiện.
- nodes: tổng số node được tạo, tính cả root.
- value: phần thưởng trung bình của node được chọn.

## 5. MCTS Modes

Registry giữ nguyên ID mcts.

MCTSDispatcher điều phối các biến thể:

| rollout | Implementation |
|---|---|
| random | MCTSAgent, Random |
| heuristic | MCTSAgent, Heuristic |
| combined | CombinedMCTSAgent |

Mode combined là bộ chọn chính sách tổng hợp,
không chỉ đại diện cho một rollout policy.

Dispatcher chuyển combined sang cấu hình
heuristic nội bộ của CombinedMCTSAgent.

Không thay đổi logic tìm kiếm của Agent gốc.

Các class thực nghiệm:

- TacticalMCTSAgent.
- FastRolloutMCTSAgent.
- CombinedMCTSAgent.

Các class này cho phép phân tích riêng
expansion và rollout trong CLI.

API default:

- rollout: random.
- iterations: 300.
- c: 1.4.

Playground khuyến nghị:

- rollout: combined.
- iterations: 300.
- c: 1.4.

Preset experiments giữ random làm baseline.

## 6. HTTP API

GET /api/agents

Trả về danh sách thuật toán và cờ ready.

Các ID công khai:

- random.
- minimax.
- mcts.

POST /api/move

Request:

```json
{
    "board": [],
    "player": 1,
    "algorithm": "mcts",
    "config": {
        "iterations": 300,
        "c": 1.4,
        "rollout": "combined",
        "seed": 42
    }
}
```

Board thực tế phải là ma trận 9×9 hợp lệ.
Mảng rỗng ở trên chỉ minh họa cấu trúc request.

Response:

- move.
- board.
- winner.
- to_move.
- metrics.

Server kiểm tra kích thước bàn cờ,
mã quân, số quân, người đến lượt,
trạng thái kết thúc và nước trả về.

Server không xác minh đầy đủ lịch sử của
mọi bàn cờ do client tự gửi.

## 7. Experiment API

POST /api/experiments

GET /api/experiments/{job_id}

GET /api/experiments/{job_id}/result

POST /api/experiments/{job_id}/cancel

Experiment runner quản lý random seed
cho từng cặp và từng quyết định AI.

Không truyền seed riêng trong competitor config.

Custom experiments hỗ trợ cả ba chế độ MCTS.

Các preset comparison, uct_c và iterations
giữ nguyên thuật toán baseline.

Tác vụ được chạy tuần tự.

Trạng thái job được lưu trong RAM.

Yêu cầu hủy được xử lý tại các điểm kiểm tra
giữa các quyết định AI.

## 8. Điều kiện tích hợp

- Unit tests đạt.
- Regression tests đạt.
- Agent trả nước đi hợp lệ.
- Metrics đúng quy ước.
- Không thay đổi kết quả baseline ngoài chủ đích.
- Dispatcher tương đương Agent gốc.
- Frontend gửi đúng cấu hình.
- CSV và JSON lưu đúng biến thể thuật toán.
- Docker CI đạt.