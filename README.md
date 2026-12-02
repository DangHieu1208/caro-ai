# Caro AI Lab

Bài tập lớn môn Trí tuệ nhân tạo —
Trường Đại học Công nghệ, Đại học Quốc gia Hà Nội (UET).

Caro AI Lab là ứng dụng chơi cờ Caro 9×9,
hỗ trợ các thuật toán tìm kiếm đối kháng và
thực nghiệm đánh giá sức mạnh, hiệu năng AI.

## 1. Chức năng

### Playground

- Người chơi đấu với AI.
- AI đấu với AI.
- Cấu hình thuật toán độc lập cho hai phía.
- Tạm dừng, tiếp tục và chạy từng bước.
- Theo dõi lịch sử nước đi.
- Thống kê thời gian và chỉ số tìm kiếm.
- Xuất nhật ký trận đấu dưới dạng CSV.

### Experiment Dashboard

- So sánh Random, MiniMax và MCTS.
- Khảo sát hệ số khám phá UCT.
- Khảo sát số iterations.
- Thực nghiệm tùy chỉnh.
- Theo dõi tiến độ và yêu cầu hủy tác vụ.
- Biểu đồ kết quả và thời gian suy luận.
- Xem chi tiết từng ván và từng quyết định AI.
- Xuất JSON và CSV.

## 2. Luật chơi

- Bàn cờ kích thước 9×9.
- X luôn đi trước.
- Hai người chơi luân phiên đánh vào ô trống.
- Có ít nhất năm quân liên tiếp theo hàng ngang,
  hàng dọc hoặc đường chéo là chiến thắng.
- Không áp dụng luật cấm hoặc luật chặn hai đầu.
- Bàn cờ đầy mà không có người thắng là hòa.

## 3. Thuật toán

### Random Agent

Chọn ngẫu nhiên một nước đi hợp lệ.

### MiniMax

- Tìm kiếm đối kháng theo độ sâu.
- Đánh giá bằng cửa sổ năm ô.
- Incremental Board Evaluation.
- Sắp xếp và giới hạn ứng viên.
- Có thể bật hoặc tắt Alpha-Beta Pruning.

### Monte Carlo Tree Search

MCTS sử dụng bốn giai đoạn:

1. Selection với UCT.
2. Expansion.
3. Simulation.
4. Backpropagation.

Nước đi cuối cùng được lựa chọn theo số lượt
thăm của node con tại root.

Các biến thể được tích hợp trên giao diện:

| Mode | Expansion | Rollout |
|---|---|---|
| random | R1 baseline | Random |
| heuristic | Heuristic V1 | Heuristic V1 |
| combined | Tactical | Fast Tactical |

Mode `combined` sử dụng Tactical Move Filtering,
bitboard, phát hiện thế thắng kép và tối ưu
bit-parallel pattern scanning.

Các biến thể nghiên cứu bổ sung gồm Tactical
Expansion-only và Fast Rollout-only, được sử dụng
trong CLI thực nghiệm nhằm phân tích đóng góp
của từng cải tiến.

### Cấu hình khuyến nghị

MCTS Optimized Combined:

- Iterations: 300.
- UCT c: 1.4.
- Rollout mode: combined.

Các mức iterations đã khảo sát bao gồm
100, 150, 200 và 300.

Playground mặc định người chơi giữ X và
MCTS Combined giữ O.

API và các preset thực nghiệm bắt buộc
vẫn sử dụng MCTS Random làm baseline mặc định.

## 4. Công nghệ

Frontend:

- React.
- TypeScript.
- Vite.
- Tailwind CSS.
- Các UI component theo phong cách shadcn/ui,
  sử dụng Radix UI.
- Recharts.
- Vitest.

Backend:

- Python 3.13.
- FastAPI.
- Uvicorn.
- Pytest.

Development:

- Docker.
- Docker Compose.
- GitHub Actions.

## 5. Khởi chạy bằng Docker

Yêu cầu:

- Git.
- Docker Desktop hoặc Docker Engine với Compose.
- Docker sử dụng Linux containers.

Không cần cài Python, Node.js hoặc npm trên host.

Clone repository:

```bash
git clone https://github.com/DangHieu1208/caro-ai.git
cd caro-ai
git switch develop
```

Khởi chạy:

```bash
docker compose up --build -d
```

Truy cập:

- Frontend: http://localhost:5173
- Swagger: http://localhost:8000/docs
- Agents: http://localhost:8000/api/agents

Kiểm tra trạng thái:

```bash
docker compose ps
```

Xem log:

```bash
docker compose logs -f
```

Dừng hệ thống:

```bash
docker compose down
```

## 6. Kiểm thử

Backend:

```bash
docker compose run --rm --no-deps backend python -m pytest -q
```

Frontend:

```bash
docker compose run --rm --no-deps frontend npm run test
```

Frontend build:

```bash
docker compose run --rm --no-deps frontend npm run build
```

Bộ kiểm thử bao gồm:

- Game Engine.
- MiniMax và Alpha-Beta.
- MCTS và UCT.
- Tactical Regression Tests.
- Fast Tactical Rollout.
- Rollout Equivalence Tests.
- REST API và MCTS Integration.
- Experiment Runner.
- Alpha-Beta Benchmark.
- Thống kê và xuất CSV.
- Shared Game Engine Fixtures.
- Official Experiment Runner.
- MCTS Extension Runner.

GitHub Actions thực hiện Backend tests,
Frontend tests, production build và
Docker integration smoke test.

## 7. Cấu trúc dự án

```text
caro-ai/
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   │   ├── minimax/
│   │   │   └── mcts/
│   │   ├── core/
│   │   └── experiments/
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.lock.txt
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   └── package-lock.json
├── shared/
│   └── fixtures/
├── experiments/
├── docs/
├── .github/workflows/
└── compose.yaml
```

## 8. Thực nghiệm

Đọc hướng dẫn tại `experiments/README.md`.

Các thực nghiệm bắt buộc:

- So sánh ba thuật toán: 60 ván.
- Khảo sát UCT: 80 ván.
- Khảo sát iterations: 60 ván.
- Alpha-Beta Benchmark trên cùng trạng thái bàn cờ.

Các thực nghiệm mở rộng:

- MCTS Heuristic Extension.
- Tactical Expansion.
- Fast Tactical Rollout.
- Ablation Study.
- Performance Optimization.
- Budget Optimization.
- Final Validation.

Mỗi cấu hình đối kháng chính thức có ít nhất
10 cặp ván, đổi bên đi trước.

Thời gian suy luận được đo bằng perf_counter,
tập trung vào lời gọi Agent.choose_move().

## 9. Kết quả cải tiến MCTS

Trên hai seed 42 và 2027, mỗi phiên bản
đối đầu MiniMax Alpha-Beta trong 40 ván:

| Phiên bản | Thắng | Hòa | Thua | Match Score |
|---|---:|---:|---:|---:|
| V1 Random | 0 | 0 | 40 | 0% |
| V2 Tactical | 3 | 16 | 21 | 27.5% |
| V3 Combined | 10 | 17 | 13 | 46.25% |

Trên ba seed 42, 2027 và 314159,
MCTS V3 Combined đạt:

- 14 thắng.
- 25 hòa.
- 21 thua.
- Tỷ lệ không thua: 65%.
- Match Score: 44.17%.

Đối thủ là MiniMax Alpha-Beta với depth 2
và candidate limit 10.

Các kết quả trên không chứng minh MCTS
mạnh hơn MiniMax trong mọi cấu hình.

### Hiệu năng

Trên laptop, seed 42, 300 iterations:

| Phiên bản | Average Search Time |
|---|---:|
| V3 trước tối ưu | 446.19 ms |
| V3 sau tối ưu | 242.85 ms |

Thời gian suy luận giảm khoảng 45.57%,
tương ứng speedup 1.84 lần.

Kết quả thắng/hòa/thua được giữ nguyên
ở mức 5/9/6 trên tập thực nghiệm này.

Trên PC, seed 42:

| Iterations | Match Score | Average Search Time |
|---:|---:|---:|
| 100 | 30% | 61.64 ms |
| 150 | 35% | 84.73 ms |
| 200 | 32.5% | 111.52 ms |
| 300 | 47.5% | 166.83 ms |

Cấu hình 300 iterations được chọn làm mặc định
để ưu tiên sức mạnh đối kháng.

Các phép đo trên laptop và PC cần được
phân biệt khi phân tích hiệu năng.

## 10. Quy trình phát triển

- main: phiên bản ổn định.
- develop: nhánh tích hợp.
- feature/minimax: module MiniMax.
- feature/mcts: module MCTS ban đầu.
- feature/frontend: giao diện và thực nghiệm.
- feature/mcts-v2: cải tiến và tích hợp MCTS.

Các thay đổi cần được kiểm thử trước khi
hợp nhất vào nhánh ổn định.

## 11. Giới hạn hiện tại

- Ứng dụng phục vụ học tập và thực nghiệm cục bộ.
- Tác vụ thực nghiệm qua Web lưu trạng thái trong RAM.
- Cần xuất kết quả trước khi Backend khởi động lại.
- Docker thống nhất môi trường phần mềm nhưng
  không loại bỏ khác biệt phần cứng.
- MCTS sử dụng tập ứng viên đã lọc, không tìm kiếm
  đầy đủ mọi nhánh hợp lệ.
- Heuristic V1 thay đổi cả expansion và rollout.
- MCTS Combined vẫn có chi phí suy luận lớn hơn
  MiniMax Alpha-Beta trong cấu hình đã khảo sát.
- Kết quả với số lượng seed hữu hạn không đại diện
  cho mọi trạng thái hoặc mọi đối thủ.

## 12. Tài liệu

- `docs/AGENT_CONTRACT.md`: hợp đồng thuật toán.
- `experiments/README.md`: phương pháp thực nghiệm.
- `experiments/results/`: kết quả chạy thực tế,
  được lưu riêng và không commit mặc định.

Các số liệu báo cáo phải có nguồn từ kết quả
thực thi thực tế của phiên bản tương ứng.