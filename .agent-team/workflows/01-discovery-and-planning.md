# 01 — Discovery, chốt kiến trúc, lập kế hoạch (B2–B3)

Người thực hiện: **Leader**, trao đổi trực tiếp với chủ dự án. Chưa có Worker nào chạy trong giai đoạn này.

## 1. Tiếp nhận tài liệu

| Đầu vào | Cách đọc |
|---|---|
| `.docx` | `pandoc -t gfm input.docx -o /tmp/x.md`, đọc theo từng phần |
| `.pdf` | `pdftotext -layout input.pdf -`, hoặc đọc trực tiếp nếu runtime hỗ trợ PDF |
| `.dbml` | Đọc trực tiếp. Lưu bản gốc vào `docs/project/database.dbml` |
| Chỉ có mô tả qua chat | Hỏi theo nhóm: mục tiêu, người dùng, luồng chính, dữ liệu, tích hợp, phi chức năng, ràng buộc |

Tài liệu dài thì có thể giao subagent `doc-analyst` (chỉ đọc) tóm tắt từng phần, rồi Leader tự tổng hợp. Subagent chỉ dùng để **đọc**, không dùng để viết code.

## 2. Hồ sơ dự án (`docs/project/`, tạo từ `.agent-team/templates/project/`)

| File | Nội dung |
|---|---|
| `requirements.md` | Yêu cầu theo module: **Xác nhận** / **Giả định** / **Chưa rõ**, kèm acceptance criteria cấp tính năng |
| `architecture.md` | Danh sách app, stack, sơ đồ luồng, contract giữa các app, auth, môi trường |
| `database.md` (+ `database.dbml`) | Bảng, quan hệ, quy tắc migration |
| `open-questions.md` | Câu hỏi mở, người quyết định, trạng thái |
| `apps/<app>.md` | Quy ước code, cấu trúc thư mục, lệnh kiểm tra của từng app (Coder đọc file này) |
| `decisions/ADR-xxxx-*.md` | Quyết định kiến trúc đã chốt |

Không tự suy diễn nghiệp vụ. Giả định chỉ thành yêu cầu khi chủ dự án xác nhận.

## 3. Chốt kiến trúc (cổng duyệt 1)

Điều kiện qua cổng:
- `open-questions.md` không còn câu hỏi chặn.
- `profile.json` đã có đủ apps, paths, lệnh kiểm tra và model.
- `agent_team.py validate` pass.
- Chủ dự án nói rõ "đồng ý kiến trúc".

Đổi số lượng hay loại app (ví dụ thêm `mobile`, bỏ `admin`) chỉ cần sửa `apps` và `coder_overrides` trong `profile.json`, không sửa core.

## 4. Kế hoạch (`docs/project/plan.json`)

Quy tắc chia task:
1. Một task, một app, một Coder, nghiệm thu được riêng. Kích thước tham chiếu (theo `GUIDE/UNIVERSAL…`, không phải giới hạn cứng): bình thường ≤ 15 file nghiệp vụ và ≤ ~2.000 dòng diff, 1 domain; vượt 30 file hoặc ~5.000 dòng hoặc > 2 domain thì nên tách, hoặc ghi lý do không tách vào `notes` của task. Loại trừ vendor, generated, lockfile, migration hàng loạt.
   - Task port/migration/clone/rewrite: lập danh sách inventory (route, schema, test gốc, job…) trước khi giao, đặt đường dẫn trong `context_refs`; mục `PORTED` phải có bằng chứng, không tính `skip`/`todo`/stub.
2. Contract trước, implement sau. Ví dụ: `BE-API-CONTRACT` → `BE-impl`, `FE-impl`, `ADMIN-impl` (FE/ADMIN `depends_on` contract).
3. **Giao diện: thiết kế trước, ghép trang sau.** Task `role: "designer"` (tokens, component nền, 1–2 trang mẫu dữ liệu giả, `docs/project/ui-guide.md`, ảnh chụp trong `docs/project/ui-preview/`) đi trước; các task trang/màn hình `depends_on` nó và cấm sửa thư mục nền (`forbidden_paths`). Chủ dự án duyệt giao diện bằng mắt trước khi merge (cổng `owner_approval`), vì sửa lúc này rẻ hơn nhiều so với sau khi nhiều trang đã viết. Nên có ảnh tham khảo/Figma và UI kit đã chọn.
4. Mỗi task có `risk` (low/medium/high/critical). High/critical dùng Reviewer mạnh hơn theo `team.reviewer_by_risk`. Task khó (nhiều module, transaction, logic nghiệp vụ phức tạp) gán `model` Coder mạnh ngay trong task.
5. Migration DB và thư mục dùng chung (`shared_paths`) có owner rõ. Không cho hai task cùng ghi một lúc.
6. Mọi acceptance criterion phải kiểm chứng được bằng test hoặc thao tác cụ thể.
7. `test_plan` nêu test cần thêm hoặc chạy.

Kiểm tra: `python3 scripts/agent_team.py plan check docs/project/plan.json`
- Lỗi (exit 1): vòng lặp dependency, `depends_on` không tồn tại, app không có trong profile, thiếu AC, path nằm ngoài app.
- Cảnh báo: hai task có thể chạy song song nhưng chồng `paths`, hoặc cùng ghi `shared_paths`.

## 5. Duyệt kế hoạch (cổng duyệt 2)

Trình bày cho chủ dự án: milestone, bảng task (app, phụ thuộc, có song song được không), số Coder chạy song song, model từng vai trò, rủi ro và câu hỏi còn lại.
Chủ dự án ra lệnh triển khai thì:

```bash
python3 scripts/agent_team.py plan import docs/project/plan.json
python3 scripts/agent_team.py report
```

Sau đó chuyển sang `02-execution-loop.md`.

Muốn đổi kế hoạch giữa chừng: sửa `plan.json`, chạy `plan check`, rồi `plan import` lại. Task đã có giữ nguyên trạng thái; task mới được thêm vào. Ghi lý do thay đổi trong `docs/project/plan-changelog.md`.
