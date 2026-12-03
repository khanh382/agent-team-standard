# Git policy

## 1. Branch

| Branch | Ai được ghi | Cách ghi |
|---|---|---|
| `dev` (integration, theo profile) | **Chỉ Leader**, qua merge PR trên GitHub | `gh pr merge` sau khi đủ điều kiện (`03-pr-and-merge.md` §3) |
| `main` / production | Ngoài phạm vi framework | Chủ dự án tự quyết |
| `task/<TASK_ID>-<slug>` | Coder của task đó | commit và `git push` thường. **Không force-push** |
| `review/<TASK_ID>-r<n>` | Không ai push | Worktree tạm cho Reviewer, xóa sau khi có verdict |

Mỗi Coder có worktree riêng do Orca tạo. Không ai làm việc trực tiếp trên checkout của `dev`.

## 2. Ma trận quyền

| Hành động | Leader | Coder | Reviewer / Bug Analyzer |
|---|---|---|---|
| Sửa code ứng dụng | ✗ (giao task) | ✓ trong `paths` | ✗ |
| Commit / push task branch của mình | – | ✓ | ✗ |
| Push trực tiếp `dev`/`main`, force-push | ✗ | ✗ | ✗ |
| Tạo / merge PR vào `dev` | ✓ | ✗ | ✗ |
| Tạo / xóa worktree, start worker | ✓ (qua Orca) | ✗ | ✗ |
| `git reset --hard`, `clean -fd`, xóa branch | Chỉ khi chủ dự án duyệt | ✗ | ✗ |

## 3. Cơ chế enforce (trung thực về mức độ)

| Lớp | Chặn được gì | Mức |
|---|---|---|
| Hook `pre-push` (`.agent-team/hooks/pre-push`, cài bằng `agent_team.py hooks install`) | Push trực tiếp lên branch protected; push xóa branch; force-push (non-fast-forward) | **PARTIAL**: client-side, `--no-verify` vượt được |
| `opencode.json` (permission của OpenCode) | Coder OpenCode: `git push --force`, push `dev`/`main`, `gh pr merge`, subagent, skill điều phối | **PARTIAL**: chỉ áp cho OpenCode, khớp theo pattern lệnh |
| `.claude/settings.json` | Agent Claude (Leader/Reviewer): force-push, push `dev`/`main`, `gh pr merge --admin`, `orca claude-teams`, `orca orchestration reset` | **PARTIAL**: áp cho mọi phiên Claude trong repo |
| **GitHub branch protection / ruleset cho `dev`** (bắt buộc PR, cấm force-push, bắt buộc checks) | Mọi hình thức push trực tiếp | **ENFORCED**. Chủ dự án cấu hình trên GitHub |
| Kiểm tra của CLI (`task review` khớp SHA, reviewer ≠ coder, giới hạn vòng) | Ghi nhận sai trạng thái | Sổ sách của Leader |

`agent_team.py doctor` báo lớp nào đã bật. Chưa bật branch protection trên GitHub thì không được coi là "đã enforce".

## 4. Ngoại lệ bootstrap
Lần đầu repo chưa có `dev`: **chủ dự án tự chạy** trong terminal (hook và quyền của agent chặn lệnh này):
`AGENT_TEAM_ALLOW_PROTECTED_PUSH=1 git push origin main:dev`
Sau đó bật branch protection cho `dev`. Mọi thay đổi tiếp theo, kể cả tài liệu `docs/project/`, đều vào `dev` qua PR.

## 5. Phân loại conflict

| Loại | Ai xử lý |
|---|---|
| TEXTUAL (cùng vùng dòng, ý nghĩa rõ) | Coder, theo phân tích của Reviewer |
| GENERATED (lockfile, code sinh tự động) | Coder: regenerate, không sửa tay |
| DEPENDENCY_ORDER (branch cũ so với dev) | Coder: `git merge origin/dev` |
| CONTRACT (API/schema/event/shared types) | **Escalate** Leader → chủ dự án |
| DATABASE (migration, thứ tự, dữ liệu) | **Escalate** |
| BUSINESS_LOGIC (hai hành vi nghiệp vụ khác nhau) | **Escalate** |
| ARCHITECTURE (ranh giới module, ownership) | **Escalate** |
| UNKNOWN | **Escalate** |

Không giải quyết bằng ours/theirs hàng loạt, không xóa logic của phía còn lại, không force-push.

## 6. Commit
`<type>(<app>): <tóm tắt> [<TASK_ID>]`, với type ∈ feat, fix, refactor, test, docs, chore. Commit chỉ chứa thay đổi của task.
