# Caro AI Lab - Experimental Methodology

## 1. Mục tiêu

- So sánh sức mạnh và chi phí suy luận của Random,
  MiniMax Alpha-Beta và MCTS UCT.
- Đánh giá hiệu quả Alpha-Beta Pruning.
- Khảo sát ảnh hưởng của hệ số UCT.
- Khảo sát ảnh hưởng của số iterations.
- Đánh giá MCTS với cải tiến kết hợp
  heuristic expansion và heuristic rollout.

## 2. Cấu hình chuẩn

MiniMax:

- Depth: 2.
- Candidate limit: 10.
- Alpha-Beta: enabled.

MCTS:

- Iterations: 300.
- UCT c: 1.4.
- Rollout: random.

Mỗi cấu hình chính thức gồm 10 cặp ván,
tương ứng 20 ván đấu.

Hai đối thủ luân phiên giữ quân X.

Random seed mặc định: 42.

## 3. Ma trận thực nghiệm

| Nhóm | Cấu hình | Số ván |
|---|---:|---:|
| Algorithm comparison | 3 | 60 |
| UCT sweep | 4 | 80 |
| Iterations sweep | 3 | 60 |
| MCTS extension | 3 | 60 |

Tổng số ván của toàn bộ kế hoạch: 260.

Một số cấu hình trùng nhau giữa các nhóm
và có thể sử dụng lại cùng seed.

Không coi các lần chạy trùng cấu hình và seed
là những mẫu độc lập bổ sung.

Alpha-Beta Benchmark được thực hiện riêng
trên ba trạng thái bàn cờ cố định.

## 4. Chuẩn bị môi trường

Chạy tất cả thực nghiệm trên cùng một máy.

Ghi nhận:

- CPU và RAM của host.
- Phiên bản Docker.
- Giới hạn tài nguyên Docker.
- Image ID.
- Python version.
- Git commit SHA.
- Random seed.

Tắt các ứng dụng sử dụng nhiều CPU.

Không chạy song song các benchmark chính thức.

Tại thư mục gốc:

```powershell
docker compose down
docker compose build

$revision = (git rev-parse HEAD).Trim()
$runId = Get-Date -Format "yyyyMMdd_HHmmss"
```

Đảm bảo mã nguồn đã được commit đầy đủ.

## 5. Smoke test

```powershell
docker compose run --rm --no-deps backend python -m app.experiments.official_runner --smoke --source-revision $revision --output "../experiments/results/smoke-$runId"
```

Smoke test chỉ kiểm tra hoạt động tích hợp.

Không sử dụng hai ván smoke test
để kết luận về sức mạnh thuật toán.

## 6. Thực nghiệm bắt buộc

```powershell
docker compose run --rm --no-deps backend python -m app.experiments.official_runner --scenario all --pairs 10 --seed 42 --source-revision $revision --output "../experiments/results/official-$runId"
```

Kết quả mong đợi:

- 10 cấu hình.
- 200 ván.
- 20 dòng dữ liệu summary.csv.
- manifest.json có status completed.

## 7. Alpha-Beta Benchmark

Depth 2:

```powershell
docker compose run --rm --no-deps backend python -m app.experiments.alpha_beta_benchmark --depth 2 --candidate-limit 10 --repeats 6 --seed 42 --output "../experiments/results/alpha-beta-depth2-$runId"
```

Depth 3:

```powershell
docker compose run --rm --no-deps backend python -m app.experiments.alpha_beta_benchmark --depth 3 --candidate-limit 10 --repeats 6 --seed 42 --output "../experiments/results/alpha-beta-depth3-$runId"
```

Giữ nguyên trạng thái bàn cờ, depth,
candidate limit và seed.

Chỉ thay đổi trạng thái Alpha-Beta Pruning.

Sử dụng median của các lần đo thời gian.

Node reduction:

(1 - nodes_ab / nodes_plain) × 100%.

Speedup:

time_plain / time_ab.

Ghi nhận Git SHA từ host vì container
không chứa thư mục .git.

## 8. MCTS Extension

```powershell
docker compose run --rm --no-deps backend python -m app.experiments.mcts_extension --pairs 10 --seed 42 --source-revision $revision --output "../experiments/results/mcts-extension-$runId"
```

Ba cấu hình:

- MCTS Random vs MCTS Heuristic.
- MCTS Random vs MiniMax AB.
- MCTS Heuristic vs MiniMax AB.

Giữ nguyên iterations = 300 và c = 1.4.

Đây là phép so sánh hai phiên bản MCTS.

Do heuristic mode đồng thời thay đổi
expansion và simulation, không diễn giải
kết quả là tác động riêng của rollout.

## 9. Chỉ số đánh giá

- Wins, Draws, Losses.
- Win Rate.
- Average Search Time.
- Nodes.
- Alpha-Beta Cutoffs.
- Iterations.
- Node Reduction.
- Speedup.

Win Rate = Wins / Total Games × 100%.

Average Search Time được tính trên
các quyết định AI của từng đối thủ.

Các giá trị không có dữ liệu phải được
ghi nhận là unavailable, không thay bằng 0.

## 10. Lưu trữ kết quả

Kết quả được lưu tại:

```text
experiments/results/
```

Mỗi đợt thực nghiệm có thư mục riêng.

Không ghi đè kết quả thực nghiệm cũ.

Lưu JSON gốc, CSV tổng hợp và thông tin môi trường.

Không sử dụng số liệu minh họa hoặc kết quả
từ prototype cũ làm kết quả bản tích hợp.

## 11. Điều kiện nghiệm thu

- Tác vụ hoàn thành không có lỗi.
- Số ván đúng với kế hoạch.
- Hai đối thủ có số lần đi trước bằng nhau.
- Wins + Draws + Losses = Total Games.
- Tổng số quyết định khớp với nhật ký nước đi.
- Mã nguồn và cấu hình thực nghiệm truy xuất được.
