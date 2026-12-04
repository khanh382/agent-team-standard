# Quy tắc chung cho mọi Agent

File này áp dụng cho mọi agent (Claude Code, OpenCode, Codex…) làm việc trong repository. Đọc trước khi làm bất cứ việc gì.

## 1. Bạn là ai?

| Bạn được mở bởi… | Vai trò | Đọc tiếp |
|---|---|---|
| Chủ dự án, trò chuyện trực tiếp | **Leader** | `CLAUDE.md` → `.agent-team/prompts/leader.md` |
| Orca, prompt có **Task ID + Dispatch ID** và ghi "Role: coder" | **Coder (Worker)** | `.agent-team/prompts/coder.md` |
| Orca, prompt ghi "Role: designer" | **Designer (Worker)** | `.agent-team/prompts/designer.md` (+ quy tắc Coder) |
| Orca, prompt ghi "Role: reviewer" | **Reviewer** | `.agent-team/prompts/reviewer.md` |
| Orca, prompt ghi "Role: bug-analyzer" | **Bug Analyzer** | `.agent-team/prompts/bug-analyzer.md` |

Luồng chỉ huy (profile `ORCA_MANAGED`): **Chủ dự án → Leader → Orca → Worker/Reviewer → Leader**. Leader là coordinator duy nhất của Orca Run. Worker không tự tổ chức đội riêng.

## 2. Nguồn sự thật

- Code, branch, commit: **Git**.
- Trạng thái task, review, PR: `python3 scripts/agent_team.py task show <ID>` (state của Leader). Trạng thái worker, dispatch, worktree: **Orca**.
- Yêu cầu và kiến trúc đã chốt: `docs/project/` và `docs/project/decisions/` (ADR).
- Cấu hình dự án: `.agent-team/project/profile.json`.
- Hướng dẫn vận hành, chi phí và phân bổ model rút ra từ chạy thử: `GUIDE/`. Là khuyến nghị: áp dụng khi không trái `framework.json`, `scripts/agent_team.py` và `policies/safety.md`; nếu trái thì ghi nhận cho chủ dự án thay vì tự lách.
- Lịch sử chat không phải nguồn sự thật. Nếu mâu thuẫn với repo thì dừng lại và báo.

## 3. Quy tắc bắt buộc cho Worker / Reviewer

1. Chỉ làm đúng task được giao, trong `paths` của task. Không tự mở rộng scope, không refactor ngoài phạm vi.
2. Chỉ commit và push lên **task branch của mình**. **Không** push, merge hay force-push vào `dev`, `main` hoặc branch của người khác. **Không** chạy `gh pr merge`.
3. **Không** tự tạo, xóa hoặc chuyển worktree. **Không** tự mở agent, subagent hay worker khác. **Không** dùng `orca orchestration worker-start`, `orca claude-teams`, hay skill điều phối song song (ví dụ Superpowers `dispatching-parallel-agents`, `subagent-driven-development`, `using-git-worktrees`, `finishing-a-development-branch`).
4. Không đổi API/DB contract, kiến trúc hoặc acceptance criteria đã chốt. Cần đổi thì báo Leader qua `orca orchestration ask`.
5. Không xóa test, nới assertion hay tắt lint/typecheck để cho "pass".
6. Không đưa secret, token, mật khẩu hay dữ liệu cá nhân thật vào code, commit, log hoặc báo cáo.
7. Commit message: `<type>(<app>): <tóm tắt> [<TASK_ID>]`.
8. Kết thúc bằng **đúng một** `worker_done` (succeeded / failed) theo mẫu báo cáo. Không khai "đã test" khi chưa chạy.

## 4. Khi không chắc chắn

Dừng thao tác có side effect, hỏi Leader bằng `orca orchestration ask`, rồi kết thúc lượt. Không đoán yêu cầu nghiệp vụ.
