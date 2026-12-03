# Phục hồi — mất context, mở phiên Leader mới, worker mất kết nối

## Leader mở phiên mới (hết context, đóng app, máy khởi động lại)

1. Đọc `AGENTS.md`, `CLAUDE.md`, `prompts/leader.md`.
2. `python3 scripts/agent_team.py doctor` và `python3 scripts/agent_team.py report`. Đây là sổ sách của bạn; lịch sử chat cũ không dùng làm căn cứ.
3. Lấy `run_id` từ `report`. Chạy `orca orchestration run-use --run <run_id>` để tiếp tục làm coordinator. Không tạo Run mới cho kế hoạch đang chạy.
4. Đối chiếu:
   - `orca orchestration worker-list --run <run_id> --include-remote` với các task IN_PROGRESS/REVIEW.
   - `orca orchestration inbox --terminal run:<run_id> --limit 50` để xem tin đã xử lý.
   - `gh pr list --base dev` với các task PR_OPEN.
   - `git log origin/dev` với các task MERGED.
5. Lệch nhau thì sửa sổ sách bằng `task set … --reason "reconcile: …"`. Không đoán; chưa rõ thì hỏi chủ dự án.

Trước khi phiên Leader dài bị nén hoặc đóng: đảm bảo mọi thay đổi trạng thái đã được ghi bằng `task …`, và ghi chú quyết định chưa chốt vào `docs/project/open-questions.md`.

## Worker mất kết nối hoặc dừng không báo

Theo `runtime/orca.md` §6–7:
- `exited` → retry đúng task bằng `--retry-of`.
- `lost` hoặc `unverifiable` → không retry. Kiểm tra `worker-show`; vẫn chưa chắc thì báo chủ dự án.
- Worktree còn thay đổi chưa commit: **không xóa, không reset**. Giao worker retry tiếp tục từ chính worktree đó.

## Tuyệt đối không
`git reset --hard`, `git clean -fd`, xóa worktree hay branch khi trạng thái chưa rõ, `orca orchestration reset` khi chưa được chủ dự án yêu cầu.
