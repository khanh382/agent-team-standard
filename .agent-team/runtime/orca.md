# Orca — lệnh dùng trong framework

> Đối chiếu với **Orca CLI 1.4.283** (`orca --help`, `orca orchestration <cmd> --help`, `orca skills get orchestration --full`).
> Trạng thái: **CONFIGURED** (đã kiểm tra cú pháp qua `--help`). Chưa chạy trọn luồng thật. Phiên bản Orca khác thì chạy lại `orca skills get orchestration --full` và cập nhật file này. Không dùng lệnh không có trong `--help`.

`ORCA` = `orca` (hoặc `orca-ide`). Luôn thêm `--environment local` khi chạy trên máy này và `--json` khi cần đọc kết quả.
Văn bản nhiều dòng thì ghi ra file rồi truyền `--spec-file` / `--body-file`. **Không dùng heredoc.**

## 1. Kiểm tra trước khi chạy

```bash
orca status --json                 # runtime.reachable phải là true (mở Orca Desktop trước)
orca agent installed --json        # ID agent dùng cho --agent (claude, opencode, codex…)
orca repo list --json              # repo đã được thêm vào Orca
git fetch origin                   # để base origin/dev là mới nhất
```

## 2. Tạo Run (1 lần cho mỗi kế hoạch được triển khai)

```bash
orca orchestration run-create --environment local --objective "<plan objective>" --json
```
Ghi `run_id`: `python3 scripts/agent_team.py run set --run-id <run_id>`.
Lưu ý: *"A Run is a namespace and home inbox. It never schedules or places workers."* Vì vậy Leader là người quyết định dispatch, theo `task ready`.

## 3. Dispatch Coder cho một task

```bash
python3 scripts/agent_team.py task brief T-0001 --role coder --write      # in ra đường dẫn brief + branch
orca worktree create --environment local --repo path:<repo_root> --name T-0001 \
     --branch <branch> --base-branch origin/dev --json
orca orchestration task-create --environment local --task-title "T-0001 <title>" --spec-file <brief_path> --json
orca orchestration worker-start --environment local --task <orca_task_id> --worktree branch:<branch> \
     --agent <agent> --model <model_id> --display-name "T-0001 coder" --json
python3 scripts/agent_team.py task start T-0001 --orca-task <orca_task_id> --dispatch <dispatch_id> \
     --agent <agent> --model <model_id> --worktree <worktree_path>
```
- **Không** truyền `--deps` cho Orca. Dependency do framework quản lý: Orca mở khóa task phụ thuộc ngay khi worker báo `succeeded`, kể cả khi chưa review hay chưa merge.
- Khởi động tối đa khoảng 4 worker cùng lúc, và không vượt `team.max_parallel_coders`.

## 4. Gửi việc tiếp cho đúng worker (fix review, fix conflict)

```bash
orca orchestration send --to dispatch:<dispatch_id> --subject "T-0001 review r1" --body-file <fix_brief_path>
```
Worker đã xong vẫn nhận được: Orca mở lại phiên hoặc tạo follow-up Task, và worker báo lại bằng `worker_done`.

## 5. Reviewer (worktree riêng, checkout đúng commit của Coder)

```bash
python3 scripts/agent_team.py task brief T-0001 --role reviewer --write    # in brief + review branch
orca worktree create --environment local --repo path:<repo_root> --name T-0001-review-r1 \
     --branch <review_branch> --base-branch origin/<task_branch> --json
orca orchestration task-create --environment local --task-title "T-0001 review r1" --spec-file <brief_path> --json
orca orchestration worker-start --environment local --task <orca_task_id> --worktree branch:<review_branch> \
     --agent <reviewer_agent> --model <reviewer_model> --display-name "T-0001 reviewer" --json
```

## 6. Khi Orca đánh thức Leader

| Tin nhắn | Việc cần làm |
|---|---|
| `worker_done` của coder | `worker-read` nếu cần → `task submit T-xxxx --sha <head>` → dispatch Reviewer |
| `worker_done` của reviewer | đọc file report → `task review …` |
| `question` | `orca orchestration reply --id <message_id> --body "<answer>"` (chỉ khi câu trả lời có trong tài liệu đã chốt; còn lại thì hỏi chủ dự án) |
| `escalation` `lost` | `orca orchestration worker-show --dispatch <id>` trước. Liveness `unverifiable` thì **không** retry, báo chủ dự án |
| `escalation` `exited` | retry: `worker-start --task <orca_task> --retry-of <dispatch_id> --worktree branch:<branch> --agent … --model …` |

Không poll, không chạy script canh chừng. Orca tự đánh thức Leader.

## 7. Dừng, hủy, dọn

```bash
orca orchestration worker-stop --dispatch <id>        # exit 1 + stop_unknown = CHƯA chắc đã dừng → worker-show, không retry mù
orca orchestration worker-list --run <run_id> --include-remote
orca worktree rm ...                                   # chỉ khi task MERGED/CANCELLED và `git status` sạch; worktree review: sau khi có verdict
```
- Sau 3 lần start thất bại liên tiếp trong một chuỗi `--retry-of`, Orca ngắt (circuit breaker). Báo chủ dự án, không lách bằng Run hay Task mới.
- `orca orchestration reset` xóa toàn bộ state điều phối. **Chỉ chạy khi chủ dự án yêu cầu.**

## 8. Bị cấm trong `ORCA_MANAGED`

`orca claude-teams`, tạo Run thứ hai cho cùng kế hoạch, worker tự gọi `worker-start`, `orchestration reset` khi chưa được phép.
