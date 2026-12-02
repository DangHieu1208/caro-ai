# Caro AI Lab

Bài tập lớn môn Trí tuệ nhân tạo —
Trường Đại học Công nghệ, Đại học Quốc gia Hà Nội (UET).

Caro AI Lab là ứng dụng chơi cờ Caro 9×9,
hỗ trợ các thuật toán tìm kiếm đối kháng
và thực nghiệm đánh giá hiệu năng AI.

## 1. Chức năng

### Playground

- Người chơi đấu với AI.
- AI đấu với AI.
- Cấu hình thuật toán độc lập cho hai phía.
- Tạm dừng, tiếp tục và chạy từng bước.
- Theo dõi lịch sử nước đi.
- Thống kê thời gian và chỉ số tìm kiếm.
- Xuất nhật ký trận đấu dưới dạng CSV.

### Experiments

- So sánh Random, MiniMax và MCTS.
- Khảo sát hệ số khám phá UCT.
- Khảo sát số iterations.
- Thực nghiệm tùy chỉnh.
- Theo dõi tiến độ và yêu cầu hủy tác vụ.
- Biểu đồ kết quả và thời gian suy luận.
- Xem chi tiết từng ván và từng quyết định AI.
- Xuất JSON và CSV.

### Algorithms

- Random Agent.
- MiniMax có hoặc không có Alpha-Beta Pruning.
- Monte Carlo Tree Search với UCT.
- MCTS Random và MCTS Heuristic.

Phiên bản MCTS Heuristic cải tiến đồng thời
chính sách mở rộng cây và mô phỏng.

## 2. Luật chơi

- Bàn cờ kích thước 9×9.
- X luôn đi trước.
- Hai người chơi luân phiên đánh vào ô trống.
- Có ít nhất năm quân liên tiếp theo hàng ngang,
  hàng dọc hoặc đường chéo là chiến thắng.
- Không áp dụng luật cấm hoặc luật chặn hai đầu.
- Bàn cờ đầy mà không có người thắng là hòa.

## 3. Công nghệ

Frontend:

- React
- TypeScript
- Vite
- Tailwind CSS
- shadcn/ui
- Recharts
- Vitest

Backend:

- Python 3.13
- FastAPI
- Uvicorn
- Pytest

Development:

- Docker
- Docker Compose
- GitHub Actions

## 4. Khởi chạy bằng Docker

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

## 5. Kiểm thử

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
- REST API.
- Experiment Runner.
- Alpha-Beta Benchmark.
- Thống kê và xuất CSV.
- Shared Game Engine Fixtures.
- Official Experiment Runner.
- MCTS Extension Runner.

## 6. Cấu trúc dự án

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

## 7. Thực nghiệm

Đọc hướng dẫn tại `experiments/README.md`.

Các thực nghiệm chính thức bao gồm:

- So sánh ba thuật toán: 60 ván.
- Khảo sát UCT: 80 ván.
- Khảo sát iterations: 60 ván.
- Alpha-Beta Benchmark trên cùng trạng thái bàn cờ.
- So sánh MCTS baseline và cải tiến: 60 ván bổ sung.

Mỗi cấu hình đối kháng chính thức có ít nhất
10 cặp ván, đổi bên đi trước.

Thời gian đo bằng perf_counter,
tập trung vào lời gọi Agent.choose_move().

## 8. Quy trình phát triển

- main: phiên bản ổn định.
- develop: nhánh tích hợp.
- feature/minimax: module MiniMax.
- feature/mcts: module MCTS.
- feature/frontend: giao diện và thực nghiệm.

Các thay đổi mới cần được kiểm thử
trước khi hợp nhất vào nhánh ổn định.

## 9. Các giới hạn hiện tại

- Ứng dụng được thiết kế cho môi trường học tập
  và thực nghiệm cục bộ.
- Tác vụ thực nghiệm qua Web lưu trạng thái trong RAM.
- Cần xuất kết quả trước khi Backend khởi động lại.
- Docker thống nhất môi trường phần mềm nhưng
  không loại bỏ khác biệt về phần cứng.
- Heuristic MCTS thay đổi cả expansion và rollout;
  kết quả so sánh không cô lập riêng tác động rollout.

## 10. Tài liệu

- `docs/AGENT_CONTRACT.md`: hợp đồng thuật toán.
- `experiments/README.md`: hướng dẫn thực nghiệm.

Các số liệu dùng trong báo cáo phải được lấy
từ kết quả thực thi thực tế của bản tích hợp.
