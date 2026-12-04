# 03 — Pull Request, merge vào `dev`, xử lý lỗi merge

Leader là người duy nhất tạo và merge PR vào nhánh tích hợp (`profile.json → git.integration_branch`, mặc định `dev`). Merge thực hiện **trên GitHub qua PR**, không push trực tiếp vào `dev`.

Công cụ: GitHub CLI `gh` (đã `gh auth login`), hoặc tích hợp GitHub của Orca nếu bạn quen dùng. Dù dùng cách nào, các điều kiện bên dưới vẫn áp dụng.

## 1. Merge từng PR một (merge queue do Leader vận hành)

Khi có nhiều task APPROVED cùng lúc, merge **lần lượt**. Ưu tiên task mà task khác đang chờ (`depends_on`), sau đó theo priority.

## 2. Tạo PR

Mặc định tạo PR sau khi review `pass`. Muốn CI chạy sớm song song với review (tiết kiệm thời gian), Leader được mở **draft PR** ngay khi `task submit`; khi đó ghi số PR bằng `task pr` sau, và chỉ merge sau khi review pass đúng SHA và PR đã chuyển sang ready.

```bash
python3 scripts/agent_team.py pr-body T-0001 --write          # tạo file mô tả PR dễ đọc, như người thật viết
gh pr create --base dev --head <task_branch> --title "<title từ pr-body>" --body-file <file>
python3 scripts/agent_team.py task pr T-0001 --url <pr_url> --number <n>
```
Nội dung PR lấy từ `.agent-team/templates/pr-body.md`: bối cảnh, thay đổi chính, cách kiểm thử (lệnh và kết quả), kết quả review, rủi ro và tác động tới app khác, task liên quan. Muốn đổi văn phong thì sửa template.

## 3. Điều kiện trước khi merge (Leader kiểm tra cả 5)

```bash
gh pr view <n> --json headRefOid,mergeable,mergeStateStatus,statusCheckRollup
```
1. `headRefOid` == head SHA đã review pass (`task show`). Khác nghĩa là có commit mới sau review, phải review lại.
2. `mergeable` = `MERGEABLE`.
3. `mergeStateStatus` không phải `BEHIND`/`DIRTY`. Nếu `BEHIND`: `gh pr update-branch <n>` sẽ tạo commit mới, nên phải chờ CI rồi cho Reviewer chạy lại test (review nhanh vòng mới).
4. GitHub checks xanh (nếu `quality_gates.require_github_checks_green`).
5. Không còn câu hỏi hay quyết định của chủ dự án đang chờ.

## 4. Merge

```bash
gh pr merge <n> --squash          # theo profile.git.merge_method; KHÔNG dùng --admin để vượt protection
python3 scripts/agent_team.py task merged T-0001 --sha <merge_commit_sha>
```
`merge_commit_sha` lấy từ `gh pr view <n> --json mergeCommit`.

## 5. Merge lỗi hoặc conflict

1. `task conflict T-0001 --note "<lỗi gh>"` → MERGE_CONFLICT (đếm vòng, quá `max_merge_conflict_rounds` thì BLOCKED).
2. `task brief T-0001 --role conflict --write` → tạo worktree review → dispatch **Reviewer** ở chế độ phân tích conflict.
3. Đọc `conflict-analysis`:
   - Có mục `escalate: true` (CONTRACT/DATABASE/BUSINESS_LOGIC/ARCHITECTURE/UNKNOWN) → hỏi chủ dự án trước.
   - Còn lại → gửi phương án cho **đúng Coder** của task (`orca orchestration send --to dispatch:<coder_dispatch> --body-file …`): `git merge origin/dev` vào task branch, giải quyết theo phương án, chạy lại test, push (không force).
4. Coder `worker_done` → `task submit --sha <mới>` → review lại (Bước 4 của 02) → quay lại mục 3 ở trên.

## 6. Sau khi merge

- Không xóa branch task ngay. Giữ lại để truy vết (`profile.git.delete_task_branch_after_merge`).
- Smoke test trên môi trường dev/staging (nếu dự án có) trước khi báo chủ dự án là milestone đã xong.
- Chủ dự án review sản phẩm thực tế. Feedback được ghi thành task hoặc bug mới (xem `bug-fix.md`), không sửa trực tiếp trên `dev`.
