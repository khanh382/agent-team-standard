# 02 — Vòng lặp thực thi trên Orca (B4)

Người điều phối: **Leader**, là coordinator duy nhất của Orca Run. Câu lệnh chính xác ở `.agent-team/runtime/orca.md`.

## Trạng thái task

```text
DRAFT → READY → IN_PROGRESS → REVIEW ─┬─ pass ─► APPROVED → PR_OPEN ─┬─► MERGED → DONE
                    ▲                  └─ changes ─► CHANGES_REQUESTED │
                    └──────────────────────────────────────────────────┴─ MERGE_CONFLICT
Ngoại lệ: BLOCKED, FAILED, CANCELLED
```

Danh sách chuyển trạng thái hợp lệ nằm trong `.agent-team/framework.json → task_lifecycle`. CLI từ chối các chuyển sai.

## Bước 0 — Bắt đầu Run (một lần)
1. `doctor` phải là READY, hoặc chỉ có WARNING đã được chủ dự án chấp nhận.
2. `orca orchestration run-create …` → `agent_team.py run set --run-id …`.

## Bước 1 — Chọn task để chạy
```bash
python3 scripts/agent_team.py task ready
```
CLI chỉ trả task READY có đủ điều kiện:
- Mọi `depends_on` đã MERGED.
- Không chồng `paths` với task đang chạy.
- Tổng số task đang ở IN_PROGRESS/CHANGES_REQUESTED/MERGE_CONFLICT chưa vượt `max_parallel_coders`.

Task DRAFT thiếu thông tin thì bổ sung trong plan rồi `task set <ID> --status READY`.

## Bước 2 — Dispatch Coder
Với mỗi task được chọn:
1. `task brief <ID> --role coder --write`
2. `orca worktree create` (branch theo brief, base `origin/dev`)
3. `task-create --spec-file <brief>`
4. `worker-start --agent/--model` lấy từ brief
5. `task start <ID> …`

Nhóm tối đa khoảng 4 worker mỗi đợt, rồi **kết thúc lượt** và chờ Orca đánh thức.

## Bước 3 — Coder báo xong (`worker_done`)
- `failed` → đọc báo cáo. Nếu nguyên nhân tạm thời thì retry (`--retry-of`, tối đa `max_failed_dispatch_retries`). Thiếu thông tin thì `task block` và hỏi chủ dự án.
- `succeeded` → kiểm tra nhanh:
  - Branch đã push.
  - `git ls-remote origin <branch>` trùng head SHA trong báo cáo.
  - Không có file ngoài `paths` (`git diff --name-only origin/dev...origin/<branch>`).
  - Sai thì gửi lại Coder, không chuyển REVIEW.
- Ổn thì `task submit <ID> --sha <head_sha> --tests pass|skipped [--tests-note "<lệnh>"] [--ci-url <run>]`. `--tests fail` bị CLI từ chối (gửi lại Coder). Nếu profile bật `quality_gates.require_tests_on_submit` thì bắt buộc `--tests pass` hoặc `--ci-url`. Có CI xanh trên đúng SHA thì ghi vào brief reviewer để Reviewer bỏ qua test nặng.

## Bước 4 — Review độc lập
1. `task brief <ID> --role reviewer --write` → tạo worktree review từ `origin/<task_branch>` → dispatch Reviewer. Agent/model do brief chỉ định: mặc định `team.roles.reviewer`, nâng lên theo `risk` của task (`team.reviewer_by_risk`), và luôn **khác Coder** theo profile. Dùng đúng model brief ghi; `task review` từ chối reviewer thấp hơn mức risk yêu cầu.
2. Khi Reviewer `worker_done`: đọc report, rồi
   ```bash
   python3 scripts/agent_team.py task review <ID> --verdict pass|changes --sha <head_sha> \
       --tests pass|fail --report <đường_dẫn_report> --reviewer-agent <a> --reviewer-model <m>
   ```
   CLI từ chối nếu `--sha` khác head SHA đang review, hoặc reviewer trùng model/agent với coder (theo `reviewer_must_differ_from_coder`).
3. Xóa worktree review (sau khi `git status` sạch, chỉ còn file report đã được CLI lưu lại).

## Bước 5 — Vòng sửa (bounded)
- `changes` → `task brief <ID> --role fix --write` (gồm các finding) → `orca orchestration send --to dispatch:<coder_dispatch> --body-file <brief>`. Khi Coder `worker_done` thì `task submit` lại và quay về Bước 4.
- Quá `max_review_rounds` thì CLI tự chuyển **BLOCKED**. Leader báo chủ dự án kèm tóm tắt các vòng review và đề xuất (tách task, đổi model, đổi phương án).

## Bước 5b — Cổng chủ dự án duyệt (task có `owner_approval`, mặc định với designer)
Sau review pass, **chưa merge**. Đưa chủ dự án xem kết quả (ảnh trong `docs/project/ui-preview/`, hoặc bản preview chạy local), chờ họ đồng ý, rồi `task approve <ID> --note "<họ nói gì>"`. `task merged` từ chối nếu thiếu duyệt hoặc nếu có commit mới sau khi duyệt. Muốn sửa: gửi yêu cầu cho đúng Designer như vòng sửa và review lại.

## Bước 6 — PR và merge
Xem `03-pr-and-merge.md`.

## Bước 7 — Sau merge
- `task merged <ID> --sha <merge_commit_sha>`.
- Chạy lại `task ready`. Các task phụ thuộc giờ có thể bắt đầu (worktree tạo từ `origin/dev` mới).
- Task đang chạy mà phụ thuộc gián tiếp vào phần vừa merge: gửi Coder lệnh `git merge origin/dev` khi cần.
- Dọn worktree của task theo `runtime/orca.md` §7.
- `task set <ID> --status DONE` khi không còn việc hậu kiểm (smoke test trên dev hay staging nếu dự án có).

## Đo hiệu quả từng model
`python3 scripts/agent_team.py report --by-model` cho biết mỗi model Coder: số task, tỷ lệ qua review ngay vòng 1, số vòng review trung bình, conflict. Dùng số này để chỉnh model ở các task sau. Token/chi phí là tùy chọn: Leader ghi số thật lấy từ Orca/provider bằng `task usage <ID> --role coder --model <m> --input-tokens … --cost …` (không ước đoán; nếu buộc phải ước thì thêm `--estimated`). `report --by-model` sẽ cộng lại và tính chi phí trên mỗi task đã merge.

## Song song mặc định: 3 Coder (backend / frontend / admin)
Profile mặc định có 3 app, mỗi app một Coder. Đổi số lượng qua `team.max_parallel_coders` và `apps`. Cùng một app có thể chạy hai task song song nếu `paths` tách biệt và `max_parallel_coders` cho phép.
