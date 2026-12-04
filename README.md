# Agent Team Standard v2 — bộ khung cho luồng Leader → Orca → Agent Team

Bộ khung vận hành để **một Leader (Claude Code chạy trong Orca)** nhận yêu cầu của bạn, chốt kiến trúc, lập kế hoạch rồi **điều phối nhiều Coder song song trên Orca**. Mỗi task đi qua review độc lập, PR rõ ràng, và được merge vào `dev`.

- Core dùng chung cho mọi dự án: quy trình, vai trò, trạng thái task, quy tắc Git.
- Phần riêng của từng dự án nằm trong `.agent-team/project/profile.json` và `docs/project/`: app, lệnh test, model, số Coder.
- Mặc định có **3 Coder song song: backend / frontend / admin**. Muốn đổi thì sửa profile, không sửa core.

## 1. Luồng làm việc

| Bước | Bạn làm | Leader / framework làm |
|---|---|---|
| **B1** | Mở **Orca Desktop** | — |
| **B2** | Mở Claude Code trong Orca, gửi `.docx` / `.pdf` / `.dbml` hoặc mô tả hệ thống | Leader chạy `doctor`, đọc tài liệu, ghi `docs/project/` (yêu cầu / giả định / câu hỏi mở), hỏi lại tới khi thống nhất → cập nhật `profile.json`, ADR (`workflows/01`) |
| **B3** | Duyệt kiến trúc và kế hoạch | Leader viết `docs/project/plan.json` (milestone, task, phụ thuộc, AC, test), chạy `plan check`, trình bày các đợt chạy song song và model cho từng vai trò |
| **B4** | Ra lệnh **"triển khai"** | `plan import` → tạo **Orca Run** → mỗi task một **worktree + branch** riêng → mở Coder (agent/model đã duyệt) → Reviewer độc lập trên worktree review riêng → sửa theo review (tối đa 3 vòng) → **PR vào `dev`** với mô tả rõ ràng → merge. Merge lỗi: Reviewer phân tích → Coder sửa → review lại → Leader merge lại (`workflows/02`, `03`) |
| Sau đó | Xem sản phẩm trên dev/staging, gửi feedback | Feedback thành task hoặc bug mới (`workflows/bug-fix.md`) |

Trên Orca Desktop bạn thấy từng worktree (`task/T-0001-…`, `review/T-0001-r1`), agent và model đang chạy. Leader được Orca đánh thức mỗi khi worker xong việc hoặc có câu hỏi, không chạy polling.

```text
Bạn ──► Leader (Claude Code) ──plan──► Orca Run ──► Coder backend │ Coder frontend │ Coder admin   (worktree riêng)
             ▲                                         │ worker_done
             │                                         ▼
             └── report / quyết định ◄── Leader ◄── Reviewer (worktree review, model khác) ──► fix loop
                                           │
                                           └──► PR → GitHub checks → merge vào dev → mở các task phụ thuộc
```

## 2. Cài vào một dự án (một lần)

```bash
# từ thư mục framework này
python3 scripts/agent_team.py init --target /path/to/project            # xem trước (không ghi gì)
python3 scripts/agent_team.py init --target /path/to/project --apply    # cài; file đã có sẵn sẽ được GIỮ NGUYÊN và báo xung đột
cd /path/to/project
python3 scripts/agent_team.py hooks install     # chặn push thẳng dev/main và force-push (mọi worktree)
python3 scripts/agent_team.py doctor            # READY / WARNING / BLOCKED kèm cách sửa
```

Chuẩn bị thêm (doctor sẽ nhắc):
- **Orca**: bật Orchestration, thêm repo vào Orca, đăng nhập các agent (Claude Code, OpenCode…).
- **GitHub**: `gh` CLI và `gh auth login` (Leader dùng để tạo và merge PR). Có nhánh `dev`. **Bật branch protection / ruleset cho `dev`**: bắt buộc PR, cấm force-push, bắt buộc status checks. Đây là lớp chặn thật sự duy nhất.
- `pandoc` (đọc .docx), `pdftotext` (đọc .pdf).

Nâng cấp framework cho dự án đã cài: `init --target … --apply --upgrade`. File framework bị sửa sẽ được backup vào `.agent-team/backups/`; `profile.json` và `docs/project/` không bao giờ bị ghi đè.

## 3. Tùy biến theo dự án (không sửa core)

| Muốn đổi | Sửa ở đâu |
|---|---|
| Thêm, bớt app (mobile, worker, landing…), đường dẫn, lệnh lint/test/build | `profile.json → apps` |
| Số Coder song song | `profile.json → team.max_parallel_coders` |
| Agent/model cho Leader (kiến trúc và điều phối), Designer, Coder (theo từng app), Reviewer (theo mức rủi ro) | `profile.json → team.roles`, `team.coder_overrides`, `team.reviewer_by_risk` (model ID thật lấy từ `opencode models` / `orca agent installed`) |
| Mức độc lập Reviewer so với Coder | `team.reviewer_must_differ_from_coder`: `model` (mặc định), `family` (khác họ model, ví dụ không dùng deepseek-v4-pro review deepseek-flash), `agent`, `none` (tắt, chủ dự án chấp nhận) |
| Thư mục dùng chung (packages/contracts) | `profile.json → shared_paths` |
| Nhánh tích hợp, kiểu merge | `profile.json → git` |
| Văn phong PR, brief, report | `.agent-team/templates/*.md` |
| Giao diện: thiết kế trước, ghép trang sau | task `role: "designer"` trong `plan.json` (chủ dự án duyệt bằng mắt trước khi merge: `task approve`) |
| Mức rủi ro từng task / model Coder riêng cho task khó | `risk`, `agent`, `model` trong task của `plan.json` |
| Số vòng review / conflict / retry tối đa | Cả dự án: `profile.json → limits` (ghi đè `framework.json → limits`). Từng task: `task set --max-review-rounds N` / `--max-merge-conflict-rounds N` |
| Bắt Coder kèm bằng chứng test khi `task submit` | `profile.json → quality_gates.require_tests_on_submit: true` (cần `--tests pass` hoặc `--ci-url`); mặc định tắt |
| Ghi token / chi phí thật | `task usage ID --model M --input-tokens … --cost …` (tùy chọn, số lấy từ Orca/provider); xem tổng bằng `report --by-model` |
| Quy ước code của từng app | `docs/project/apps/<app>.md` (Coder đọc qua brief) |

Dự án lớn: chia nhiều milestone trong `plan.json`, cho mỗi app nhiều task song song khi `paths` tách biệt, và tăng `max_parallel_coders` dần dựa trên tỷ lệ review fail và conflict thực tế.

## 4. Cấu trúc

```text
AGENTS.md / CLAUDE.md              # entry: ai là Leader, ai là Worker, quy tắc chung
opencode.json                      # quyền cho Coder OpenCode: chặn force-push, push dev/main, gh pr merge, subagent, skill điều phối
.claude/settings.json, agents/     # chặn lệnh nguy hiểm cho phiên Claude; subagent CHỈ ĐỌC: doc-analyst, bug-analyzer
.agent-team/
  framework.json                   # core: profile ORCA_MANAGED, state machine task, giới hạn, quy tắc Git, file nào do framework quản lý
  project/profile.json             # ← PHẦN CỦA DỰ ÁN
  prompts/                         # leader, designer, coder, reviewer, bug-analyzer
  workflows/                       # 01 discovery+plan, 02 vòng thực thi, 03 PR+merge, bug-fix, recovery
  policies/                        # git (ma trận quyền, phân loại conflict), safety (duyệt, secret, Superpowers)
  runtime/orca.md                  # lệnh Orca 1.4.283 đã đối chiếu
  schemas/ templates/ hooks/
  state/                           # sổ task của Leader (gitignored, tự tạo)
docs/project/                      # ← tài liệu dự án: requirements, architecture, database, plan.json, ADR
scripts/agent_team.py              # CLI (Python 3.9+, chỉ thư viện chuẩn)
tests/                             # 39 test
```

## 5. CLI cho Leader

```text
doctor | validate | report
plan check FILE | plan import FILE
run set --run-id ID
task ready | list | show ID
task brief ID --role coder|reviewer|fix|conflict|bug-analyzer --write
task start ID --dispatch D --orca-task O     → IN_PROGRESS
task submit ID --sha SHA [--tests pass|fail|skipped] [--ci-url U]   → REVIEW (--tests fail bị từ chối)
task usage ID [--role R] [--model M] [--input-tokens N --output-tokens N --cache-read-tokens N --cost X]   → ghi token/chi phí (tùy chọn)
task review ID --verdict pass|changes --sha SHA --tests pass|fail --report FILE --reviewer-model M
task pr ID --url U --number N                → PR_OPEN
task conflict ID --note "..."                → MERGE_CONFLICT
task merged ID --sha SHA                     → MERGED
task block | set ID --status S --reason "..."
task approve ID --note "..."                → ghi chủ dự án đã duyệt (task designer/owner_approval)
pr-body ID --write
report --by-model                           → tỷ lệ qua review vòng 1, số vòng review TB, token/chi phí (nếu có `task usage`) theo model
init --target DIR [--apply] [--upgrade] | hooks install
```

CLI từ chối các bước sai quy trình:
- Dispatch task khi dependency chưa merge, khi chồng path với task đang chạy, hoặc khi vượt số Coder.
- Review sai head SHA, hoặc Reviewer trùng model với Coder.
- `pass` khi tests fail hoặc report còn finding BLOCKER/MAJOR.
- Mở PR hoặc ghi merge khi chưa có review pass đúng SHA, hoặc (task giao diện) khi chủ dự án chưa duyệt đúng SHA đó.
- Reviewer thấp hơn mức `risk` của task.
- Vượt giới hạn vòng review hoặc conflict thì task tự chuyển BLOCKED và chờ bạn quyết định.

Mọi thay đổi trạng thái đều ghi vào `.agent-team/state/events.jsonl`.

## 6. Cái gì thật sự được chặn

| Cơ chế | Trạng thái |
|---|---|
| Kiểm tra quy trình của CLI (SHA, độc lập, giới hạn, phụ thuộc) | **Đã kiểm thử** (39 test) |
| Hook `pre-push` (push dev/main, force-push, xóa branch) | **Đã kiểm thử**. Client-side, `--no-verify` vượt được |
| `opencode.json` deny rules | OpenCode 2.4.3 **load đúng** (`opencode debug agents`). Chặn theo pattern lệnh nên chưa kín mọi cách viết |
| `.claude/settings.json` deny rules | Đã cấu hình, chặn theo prefix lệnh |
| GitHub branch protection cho `dev` | **Bạn cần tự bật.** Chưa bật thì chưa thể nói là "đã enforce" |
| Luồng Orca thật (worktree, worker-start, send) | Cú pháp đã đối chiếu với `--help` của Orca 1.4.283; **chưa chạy thử trọn vòng** trên một dự án thật |

## 7. So với v1

- **Bỏ** những gì không phục vụ luồng này: state PostgreSQL và control-plane blueprint (Orca giữ trạng thái worker, CLI giữ sổ task); 6 file config rời (gộp vào `framework.json` + `profile.json`); các role cứng `coder-api/web/admin`, `qa-validator`, `release-manager`, `bug-manager`; `.opencode/agents` dạng subagent (Orca mở OpenCode ở agent chính nên các file đó không có tác dụng; thay bằng `opencode.json`); `.cursor`; workflow release lên `main` (ngoài phạm vi).
- **Thêm**: Leader là coordinator duy nhất của Orca Run; profile dự án; plan có DAG và kiểm tra chồng path; review độc lập trên worktree riêng; vòng sửa có giới hạn; PR do Leader tạo và merge, kèm mô tả như người viết; quy trình xử lý merge conflict; bootstrap và upgrade an toàn; doctor; hook chặn push.

Thư mục `GUIDE/` (nằm ngoài core, rút ra từ chạy thử) gồm:
- `UNIVERSAL EXECUTION & COST OPTIMIZATION GUIDE.md`: chuẩn chung về kích thước task, review delta, test phân tầng, ngân sách.
- `AGENT_MODEL_ALLOCATION_GUIDE_ORCA.md`: phân bổ model cho luồng `ORCA_MANAGED` (luồng của framework này).
- `AGENT_MODEL_ALLOCATION_GUIDE_NORMAL.md`: profile headless không Orca (daemon, auto-merge). **Ngoài phạm vi `ORCA_MANAGED`**, chưa có CLI hỗ trợ; chỉ tham khảo.

Model ID và giá trong guide chỉ để Leader đề xuất cho bạn duyệt; ID thật lấy từ `opencode models` / `orca agent installed`.
