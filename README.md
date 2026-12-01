# AGENT TEAM STANDARD — Starter Architecture v1.0.0

Bộ khung mặc định cho hệ thống Agent Team phát triển phần mềm, được thiết kế quanh mô hình:

- **Orca**: workspace, worktree, session và lớp điều phối worker (khi runtime hỗ trợ).
- **Claude Code**: Technical Leader / Planner / người giữ định hướng kiến trúc.
- **OpenCode**: môi trường chạy các Coder Worker và Reviewer.
- **DeepSeek Flash**: model Coder mặc định theo lựa chọn của người vận hành.
- **GPT-6 Astra**: model Reviewer độc lập theo lựa chọn của người vận hành.
- **QA**: công cụ kiểm thử tự động của dự án (ví dụ Playwright, test runner, lint, typecheck, build).
- **Human Owner**: phê duyệt các quyết định có rủi ro và nghiệm thu cuối.

> Đây là **bộ khung kiến trúc và quy trình**, không phải một dịch vụ orchestration chạy nền đã được cài sẵn. Nó cung cấp vai trò, prompt, workflow, policy, schema lưu trạng thái, mẫu báo cáo và một CLI hỗ trợ tạo/kiểm tra metadata. Kết nối thực tế giữa Orca, Claude Code, OpenCode, model provider và CI cần được cấu hình/kiểm thử trong môi trường sử dụng.

## 1. Nguyên tắc cốt lõi

1. **State ngoài context**: task, bug, dispatch, checkpoint và quyết định phải được lưu bền vững; không lấy lịch sử chat làm nguồn trạng thái duy nhất.
2. **Single task owner**: mỗi task có một Worker chịu trách nhiệm chính. Các Agent khác review hoặc hỗ trợ theo phạm vi rõ ràng.
3. **Worktree isolation**: mặc định mỗi Worker sửa code trong worktree/branch riêng. Không để hai Worker cùng ghi vào một tập file.
4. **Contract first**: API contract, database contract và shared types phải được thống nhất trước khi chia việc song song.
5. **Independent review**: Reviewer không phải người viết phần code đang review; Reviewer mặc định chỉ đọc.
6. **QA evidence**: không đóng task/bug chỉ vì Coder nói đã xong. Phải có bằng chứng kiểm thử phù hợp.
7. **Context lifecycle**: checkpoint trước khi context cạn; rotation ở điểm an toàn; Agent mới phải xác minh repo state trước khi tiếp tục.
8. **Bounded autonomy**: retry, số Worker đồng thời, chi phí, quyền truy cập và hành động nguy hiểm đều có giới hạn.
9. **No silent architecture drift**: thay đổi quy tắc kiến trúc hoặc contract đã duyệt cần ADR/decision gate.
10. **Human approval**: production deploy, destructive migration, xử lý dữ liệu thật, thay đổi bảo mật/secret và quyết định có tác động lớn cần người phụ trách duyệt.

## 2. Cấu trúc thư mục

```text
.
├── AGENTS.md                         # Quy tắc chung cho coding agents
├── CLAUDE.md                         # Chỉ dẫn ngắn cho Claude Code
├── .agent-team/
│   ├── config/                       # Cấu hình team, routing, context, QA, retry
│   ├── schemas/                      # JSON Schema cho task/bug/checkpoint/decision
│   ├── prompts/                      # Prompt chuẩn theo vai trò
│   ├── workflows/                    # Quy trình feature, bug, context, release
│   ├── policies/                     # Git, concurrency, security, memory
│   ├── templates/                    # Mẫu task, bug, handoff, QA, ADR
│   ├── storage/                      # SQL schema cho state store PostgreSQL
│   └── state/                        # Metadata cục bộ (không chứa source code)
├── .claude/agents/                   # Subagents cho Claude Code
├── .opencode/agents/                 # Subagents cho OpenCode
├── .cursor/rules/                    # Rule tương thích Cursor (tùy chọn)
├── adapters/orca/                    # Runbook tích hợp Orca
├── scripts/agent_team.py             # CLI trợ giúp metadata/checkpoint/validation
└── tests/                             # Test cho CLI trợ giúp
```

## 3. Vai trò và routing mặc định

| Vai trò | Runtime | Trách nhiệm |
|---|---|---|
| Technical Leader | Claude Code | Hiểu mục tiêu, kiến trúc, chia task, quyết định tích hợp |
| Planner / Architect | Claude Code hoặc subagent | Thiết kế, dependency graph, ADR, contract |
| API Coder | OpenCode | Backend/API/database theo task scope |
| Web Coder | OpenCode | Frontend người dùng |
| Admin Coder | OpenCode | Frontend quản trị |
| General Coder | OpenCode | Task độc lập không thuộc các miền trên |
| Bug Manager / Analyzer | Claude Code | Tiếp nhận, phân loại, phân tích và lập kế hoạch sửa lỗi |
| Reviewer | OpenCode + model độc lập | Review diff, rủi ro, regression; không tự sửa phần được review |
| QA Validator | QA runner + Agent hỗ trợ | Chạy test và cung cấp evidence |
| Recovery Agent | Claude Code hoặc OpenCode | Đọc checkpoint, xác minh state, tiếp quản task |

Tên model cụ thể không được hardcode. Cấu hình provider/model trong công cụ tương ứng và chỉ đưa model ID đã xác minh vào lệnh chạy Worker.

## 4. Bắt đầu nhanh

### Bước 1 — Giải nén bộ khung vào repository

Sao chép các file/thư mục trong ZIP vào **root của repository dự án**. Bộ khung không tạo sẵn `apps/api`, `apps/web` hay `apps/admin`; các thư mục sản phẩm phụ thuộc dự án cụ thể.

Nếu repository đã có `AGENTS.md`, `CLAUDE.md`, `.claude`, `.opencode` hoặc `.cursor`, hãy merge nội dung, không ghi đè mù quáng.

### Bước 2 — Kiểm tra bộ khung

Yêu cầu Python 3.9+ (chỉ dùng standard library):

```bash
python3 scripts/agent_team.py validate
python3 -m unittest discover -s tests -v
```

### Bước 3 — Khai báo model trong công cụ

- Trong OpenCode: kiểm tra provider và model bằng giao diện/CLI phiên bản đang cài; chọn model Coder cho Worker và model độc lập cho Reviewer.
- Trong Claude Code: đăng nhập và xác nhận quyền sử dụng model được chọn.
- Trong Orca: xác nhận agent runtime tương ứng có sẵn trên máy/host chạy Worker.
- Không copy model ID ví dụ từ tài liệu khác nếu chưa xuất hiện trong danh sách model của chính môi trường đó.

### Bước 4 — Kiểm tra Orca trước khi chạy orchestration

Tham khảo `adapters/orca/ORCHESTRATION_RUNBOOK.md`. Tài liệu Orca hiện đánh dấu orchestration là **Experimental**. Hãy chạy `orca status --json` và đọc skill hiện hành trước khi dùng lệnh orchestration. Lệnh và flags có thể thay đổi theo phiên bản.

### Bước 5 — Bắt đầu với 2 Worker

Mặc định `max_concurrent_workers = 2`. Chỉ tăng dần lên 3–4 khi đã chứng minh task được tách biệt, contract ổn định, reviewer/QA hoạt động và không có xung đột worktree.

### Bước 6 — Tạo task hoặc bug

```bash
python3 scripts/agent_team.py new-task --title "Implement account profile endpoint" --type feature --priority high --module api
python3 scripts/agent_team.py new-bug --title "Login does not redirect" --severity S1 --module web --expected "Redirect to dashboard" --actual "Stays on login page"
python3 scripts/agent_team.py board
```

Các file được tạo trong `.agent-team/state/`. Không đưa secret, token, mật khẩu hoặc dữ liệu cá nhân thật vào metadata.

## 5. Context policy — điểm cần nhớ

Các ngưỡng ban đầu trong `config/context-policy.json` là ngưỡng vận hành đề xuất, **không phải số đo chính xác cho mọi model/tool**:

- 60%: monitor và đồng bộ trạng thái.
- 75%: tạo checkpoint đầy đủ.
- 85%: dừng nhận task mới, chuẩn bị rotation ở điểm an toàn.
- 90%: trạng thái khẩn cấp; bảo toàn công việc trước.

Chỉ dùng phần trăm nếu runtime cung cấp usage/token window đáng tin cậy. Nếu không có telemetry, dùng step-count/ước lượng thận trọng và checkpoint định kỳ; không giả vờ có số phần trăm chính xác. Không rotation giữa lệnh ghi file, migration hoặc thao tác không thể khôi phục.

## 6. Luồng sửa bug

1. Bug Intake nhận mô tả, bước tái hiện, expected/actual, ảnh/log và môi trường.
2. Bug Manager deduplicate, phân severity, gắn module và kiểm tra thông tin còn thiếu.
3. Bug Analyzer tìm nguyên nhân có bằng chứng, không đoán rồi sửa ngay.
4. Task Scheduler tạo task có scope, acceptance criteria, dependency và giới hạn retry.
5. Coder sửa trong worktree riêng.
6. Reviewer kiểm tra diff và regression risk.
7. QA chạy test tái hiện bug + regression liên quan.
8. Chỉ chuyển `RESOLVED` khi có evidence. Nếu fail: `REOPENED`/`IN_PROGRESS`, có lý do và giới hạn retry.

Chi tiết: `.agent-team/workflows/bug-fix.md`.

## 7. Lưu trữ state

- Starter có file-based metadata để bắt đầu và demo quy trình.
- Với môi trường nhiều Agent/worker hoặc chạy lâu dài, dùng PostgreSQL làm nguồn trạng thái chính, theo schema trong `storage/postgres-schema.sql`.
- Git là nguồn sự thật cho code/commit; state store là nguồn sự thật cho ownership, task status, dispatch, checkpoint, QA và audit.
- Không lưu API keys, passwords, access tokens hoặc secret trong Git, prompt, bug report, checkpoint hay log.

## 8. Những gì bộ khung chưa tự động làm

- Không tự tạo provider API key hoặc đăng nhập vào tài khoản model.
- Không tự cài/khởi chạy Orca, Claude Code, OpenCode, PostgreSQL, Redis, Playwright hay CI.
- Không tự khởi tạo một dịch vụ scheduler chạy nền; muốn tự động hoàn toàn cần triển khai control-plane/service và adapter gọi runtime tương ứng.
- Không giả định tính năng Orca Experimental luôn bật hoặc flags giống nhau ở mọi phiên bản.
- Không tự động merge/deploy production hoặc chạy destructive migration.

## 9. Tài liệu nên đọc theo thứ tự

1. `AGENTS.md`
2. `.agent-team/workflows/00-operating-model.md`
3. `.agent-team/config/team.json`
4. `.agent-team/policies/concurrency.md`
5. `.agent-team/workflows/bug-fix.md`
6. `.agent-team/workflows/context-lifecycle.md`
7. `adapters/orca/ORCHESTRATION_RUNBOOK.md`

## 10. Tài liệu tham khảo chính thức

- Orca Orchestration: https://orca.dev/docs/cli/orchestration
- OpenCode Agents: https://opencode.ai/docs/agents
- OpenCode Instructions / AGENTS.md: https://opencode.ai/docs/instructions
- Claude Code subagents: https://docs.anthropic.com/en/docs/claude-code/sub-agents

Kiểm tra lại tài liệu chính thức trước khi cập nhật adapter, vì CLI, schema và tính năng có thể thay đổi.
