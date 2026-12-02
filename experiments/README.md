# Caro AI Lab - Experimental Methodology

## 1. Mục tiêu

- So sánh sức mạnh và chi phí suy luận của Random,
  MiniMax Alpha-Beta và MCTS UCT.
- Đánh giá hiệu quả Alpha-Beta Pruning.
- Khảo sát ảnh hưởng của hệ số UCT.
- Khảo sát ảnh hưởng của số iterations.
- Đánh giá cải tiến Tactical Expansion.
- Đánh giá cải tiến Fast Tactical Rollout.
- Phân tích đóng góp của từng cải tiến.
- Đánh giá hiệu quả tối ưu thời gian suy luận.

## 2. Cấu hình chuẩn

MiniMax:

- Depth: 2.
- Candidate limit: 10.
- Alpha-Beta: enabled.

MCTS baseline:

- Iterations: 300.
- UCT c: 1.4.
- Rollout: random.

Mỗi cấu hình chính thức gồm 10 cặp ván,
tương ứng 20 ván đấu.

Hai đối thủ luân phiên giữ quân X.

Random seed mặc định: 42.

## 3. Ma trận thực nghiệm bắt buộc

| Nhóm | Cấu hình | Số ván |
|---|---:|---:|
| Algorithm comparison | 3 | 60 |
| UCT sweep | 4 | 80 |
| Iterations sweep | 3 | 60 |

Tổng cộng: 200 ván.

MCTS Heuristic Extension bổ sung 60 ván.

Alpha-Beta Benchmark được thực hiện riêng
trên ba trạng thái bàn cờ cố định.

Các cấu hình trùng nhau sử dụng cùng seed
không được coi là những mẫu độc lập bổ sung.

## 4. Chuẩn bị môi trường

Các phép đo cần đối sánh trực tiếp về thời gian
phải được thực hiện trong cùng môi trường.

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
docker compose build backend

$revision = (git rev-parse HEAD).Trim()
$runId = Get-Date -Format "yyyyMMdd_HHmmss"
```

Đảm bảo mã nguồn đã được commit đầy đủ
và không chỉnh sửa trong quá trình đo.

## 5. Smoke test

```powershell
docker compose run --rm --no-deps backend python -m app.experiments.official_runner --smoke --source-revision $revision --output "../experiments/results/smoke-$runId"
```

Smoke test chỉ kiểm tra hoạt động tích hợp,
không dùng để kết luận sức mạnh thuật toán.

## 6. Thực nghiệm bắt buộc

```powershell
docker compose run --rm --no-deps backend python -m app.experiments.official_runner --scenario all --pairs 10 --seed 42 --source-revision $revision --output "../experiments/results/official-$runId"
```

Kết quả mong đợi:

- 10 cấu hình.
- 200 ván.
- 20 dòng dữ liệu summary.csv.
- manifest.json có status completed.

Các preset chính thức sử dụng MCTS Random,
không thay thế bằng Optimized Combined.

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

Hai độ sâu, ba trạng thái, hai chế độ tìm kiếm
và sáu lần lặp tạo ra 72 phép tìm kiếm.

Ghi nhận Git SHA từ host vì container
không chứa thư mục .git.

## 8. MCTS Heuristic Extension

```powershell
docker compose run --rm --no-deps backend python -m app.experiments.mcts_extension --pairs 10 --seed 42 --source-revision $revision --output "../experiments/results/mcts-extension-$runId"
```

Ba cấu hình:

- MCTS Random vs MCTS Heuristic.
- MCTS Random vs MiniMax AB.
- MCTS Heuristic vs MiniMax AB.

Giữ nguyên iterations = 300 và c = 1.4.

Do heuristic mode đồng thời thay đổi
expansion và simulation, không diễn giải
kết quả là tác động riêng của rollout.

## 9. Tactical Expansion

So sánh MCTS Random và Tactical MCTS
với cùng MiniMax Alpha-Beta.

```powershell
foreach ($seed in @(42, 2027)) {
    docker compose run --rm --no-deps backend python -m app.experiments.tactical_pilot --pairs 10 --iterations 300 --seed $seed --include-baseline --source-revision $revision --output "../experiments/results/tactical-$seed-$runId"

    if ($LASTEXITCODE -ne 0) {
        throw "Tactical experiment failed"
    }
}
```

Tổng cộng 80 ván.

Tactical MCTS giữ nguyên Random rollout,
chỉ thay đổi chính sách expansion.

## 10. Ablation Study

Bốn biến thể:

| Variant | Expansion | Rollout |
|---|---|---|
| v1_random | R1 | Random |
| v2_expansion | Tactical | Random |
| v3_rollout | R1 | Fast Tactical |
| v3_combined | Tactical | Fast Tactical |

Đối thủ cố định là MiniMax Alpha-Beta
với depth 2 và candidate limit 10.

Giữ nguyên iterations, UCT c và random seed.

Chạy đầy đủ bốn biến thể:

```powershell
docker compose run --rm --no-deps backend python -m app.experiments.rollout_pilot --variant all --include-controls --pairs 10 --iterations 300 --seed 42 --source-revision $revision --output "../experiments/results/ablation-$runId"
```

Mỗi seed có 80 ván nếu chạy cả bốn biến thể.

Có thể bỏ --include-controls khi đã có
kết quả baseline tương ứng và điều kiện
thực nghiệm không thay đổi.

Các kết quả thực tế đã thu thập trên seed 42:

| Variant | Thắng | Hòa | Thua |
|---|---:|---:|---:|
| v1_random | 0 | 0 | 20 |
| v2_expansion | 1 | 7 | 12 |
| v3_rollout | 0 | 0 | 20 |
| v3_combined | 5 | 9 | 6 |

Kết quả cho thấy tác dụng tích cực của
Tactical Expansion và sự kết hợp giữa
Tactical Expansion với Fast Tactical Rollout.

Không suy rộng kết luận này cho mọi seed.

## 11. Performance Optimization

Sử dụng cProfile để xác định điểm nghẽn:

```powershell
docker compose run --rm --no-deps backend python -m cProfile -o "../experiments/results/combined-$runId.prof" -m app.experiments.rollout_pilot --variant combined --pairs 1 --iterations 100 --seed 42 --source-revision $revision --output "../experiments/results/profile-$runId"
```

Đọc profiling:

```powershell
docker compose run --rm --no-deps backend python -c "import pstats; pstats.Stats('../experiments/results/combined-$runId.prof').strip_dirs().sort_stats('cumulative').print_stats(25)"
```

Các cải tiến:

- Tính trước khoảng dịch bit.
- Bỏ qua hướng không còn cửa sổ hợp lệ.
- Giảm lời gọi hàm spread.
- Tái sử dụng thông tin cửa sổ ba quân.
- Loại bỏ quét cửa sổ dư thừa khi tìm fork.

Kiểm tra tính tương đương:

```powershell
docker compose run --rm --no-deps backend python -m pytest tests/test_mcts_rollout_equivalence.py -q
```

Không sử dụng thời gian chạy có profiler
làm số liệu benchmark chính thức.

So sánh trước và sau tối ưu trên laptop,
seed 42, 300 iterations:

- Trước: 446.185 ms/nước.
- Sau: 242.847 ms/nước.
- Giảm: 45.57%.
- Speedup: 1.84 lần.
- Kết quả thắng/hòa/thua: 5/9/6 ở cả hai lần.

Kết quả tổng hợp giống nhau không thay thế
cho việc đối chiếu nhật ký từng nước đi
khi cần xác minh tính tương đương tuyệt đối.

## 12. Budget Optimization

Khảo sát số iterations trên cùng PC:

```powershell
foreach ($n in @(100, 150, 200, 300)) {
    docker compose run --rm --no-deps backend python -m app.experiments.rollout_pilot --variant combined --pairs 10 --iterations $n --seed 42 --source-revision $revision --output "../experiments/results/pc-budget-$n-$runId"

    if ($LASTEXITCODE -ne 0) {
        throw "Budget experiment failed"
    }
}
```

Kết quả:

| Iterations | W | D | L | Score | Time (ms) |
|---:|---:|---:|---:|---:|---:|
| 100 | 1 | 10 | 9 | 30% | 61.64 |
| 150 | 2 | 10 | 8 | 35% | 84.73 |
| 200 | 1 | 11 | 8 | 32.5% | 111.52 |
| 300 | 5 | 9 | 6 | 47.5% | 166.83 |

Chọn cấu hình 300 iterations để ưu tiên
sức mạnh đối kháng.

## 13. Final Validation

Cấu hình:

- Tactical Expansion.
- Fast Tactical Rollout đã tối ưu.
- Iterations: 300.
- UCT c: 1.4.

Lệnh tái lập:

```powershell
foreach ($seed in @(42, 2027, 314159)) {
    docker compose run --rm --no-deps backend python -m app.experiments.rollout_pilot --variant combined --pairs 10 --iterations 300 --seed $seed --source-revision $revision --output "../experiments/results/validation-$seed-$runId"

    if ($LASTEXITCODE -ne 0) {
        throw "Validation failed"
    }
}
```

Kết quả đã ghi nhận:

| Seed | W | D | L | Match Score | Host |
|---:|---:|---:|---:|---:|---|
| 42 | 5 | 9 | 6 | 47.5% | PC |
| 2027 | 5 | 8 | 7 | 45% | Laptop |
| 314159 | 4 | 8 | 8 | 40% | PC |

Tổng cộng 60 ván:

- Wins: 14.
- Draws: 25.
- Losses: 21.
- Win Rate: 23.33%.
- Non-loss Rate: 65%.
- Match Score: 44.17%.

Không gộp thời gian suy luận trên hai máy
thành một kết quả benchmark phần cứng.

## 14. Chỉ số đánh giá

- Wins, Draws, Losses.
- Win Rate.
- Non-loss Rate.
- Match Score.
- Average Search Time.
- Nodes.
- Alpha-Beta Cutoffs.
- Iterations.
- Node Reduction.
- Speedup.

Win Rate = Wins / Total Games × 100%.

Non-loss Rate =
(Wins + Draws) / Total Games × 100%.

Match Score =
(Wins + 0.5 × Draws) / Total Games × 100%.

Average Search Time được tính trên
các quyết định AI của từng đối thủ.

MiniMax nodes không tính root.

MCTS nodes tính root và các node được tạo,
không đồng nhất với iterations.

Không so sánh trực tiếp node count giữa
hai thuật toán như cùng một đơn vị công việc.

Các giá trị không có dữ liệu phải được
ghi nhận là unavailable, không thay bằng 0.

## 15. Lưu trữ kết quả

Kết quả được lưu tại:

```text
experiments/results/
```

Mỗi đợt thực nghiệm có thư mục riêng.

Không ghi đè kết quả thực nghiệm cũ.

Lưu JSON gốc, CSV tổng hợp, profiling
và thông tin môi trường tương ứng.

Kết quả cũ vẫn gắn với Git SHA tại thời điểm chạy,
không cập nhật SHA thành commit release mới.

Thư mục results được Git ignore.
Cần sao lưu riêng khi chuyển máy hoặc nộp bài.

## 16. Điều kiện nghiệm thu

- Tác vụ hoàn thành không có lỗi.
- Số ván đúng với kế hoạch.
- Hai đối thủ có số lần đi trước bằng nhau.
- Wins + Draws + Losses = Total Games.
- Tổng số quyết định khớp nhật ký nước đi.
- Mã nguồn và cấu hình thực nghiệm truy xuất được.
- Không sử dụng số liệu minh họa làm kết quả thực tế.