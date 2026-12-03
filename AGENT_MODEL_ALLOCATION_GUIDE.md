# AGENT MODEL ALLOCATION GUIDE — v3

Hướng dẫn **gợi ý** phân bổ agent/model cho luồng `ORCA_MANAGED` của framework v2 (Leader → Orca → Designer/Coder/Reviewer).

- **Nằm ngoài Framework Core.** Không phải luật cứng. Model thật được khai báo trong `.agent-team/project/profile.json`; Leader chỉ dùng file này để đề xuất, chủ dự án duyệt.
- **Giá và model ID** lấy từ bản v2 của tài liệu này (đối chiếu ngày 02-12-2026) và **chưa được kiểm chứng lại**. Xem lại trang giá chính thức trước khi lập ngân sách; model ID phải khớp danh sách của runtime thực tế.
- Trạng thái đã kiểm tra trên máy dựng framework (03-12-2026): `opencode models` chỉ có `opencode/deepseek-v4.1-flash-free`; **chưa** có model qua provider DeepSeek (`opencode auth list` chỉ có OpenAI). `deepseek-flash` chưa dùng được cho đến khi chạy `opencode auth login` và lấy đúng ID từ `opencode models`.

## 1. Các vai trò (chỉ những gì luồng này thật sự dùng)

| Vai trò (`team.roles`) | Việc | Mặc định gợi ý | Ghi chú |
|---|---|---|---|
| `leader` | Discovery, kiến trúc, lập kế hoạch, xử lý conflict/escalation | Model suy luận mạnh nhất | Chỉ cần ở Giai đoạn 1–3 và khi có tình huống khó |
| `leader_execution` | Vòng điều phối: chạy lệnh, đọc báo cáo, tạo/merge PR | Model tầm trung | Chuyển bằng `/model` khi chủ dự án ra lệnh "triển khai". Vòng này chủ yếu là lệnh cơ học |
| `designer` | Nền giao diện: tokens, component, trang mẫu, ui-guide | Model tầm trung–mạnh (Claude) | Một lần cho mỗi app/giao diện; đầu ra nhỏ, ảnh hưởng lớn. Chỉ nâng lên model mạnh nhất nếu chủ dự án chưa hài lòng sau một vòng |
| `coder` (+ `coder_overrides` theo app) | Viết code theo task | Model rẻ cho việc rõ ràng; model tầm trung cho việc khó | Chọn theo từng task (mục 3) |
| `reviewer` (+ `reviewer_by_risk`) | Review độc lập, tự chạy lại test | Model tầm trung | Nâng lên model mạnh cho task `high`/`critical`. Luôn khác model của Coder |
| `bug_analyzer` | Tìm nguyên nhân bug (chỉ đọc) | Model tầm trung | Dùng khi nguyên nhân chưa rõ |
| `doc-analyst` (subagent chỉ đọc) | Tóm tắt tài liệu lớn lúc Discovery | Model rẻ/tầm trung | Không viết code |

Orca không dùng LLM cho điều phối. Test, lint, build và merge là lệnh cơ học, không cần model.

## 2. Registry tham khảo (đối chiếu 02-12-2026, chưa kiểm chứng lại)

| Model | ID dùng với runtime | Input / Output (USD/MTok) | Hợp với |
|---|---|---|---|
| DeepSeek Flash | `deepseek-flash` (**xác minh qua `opencode models`**) | off-peak 0.15 / 0.60; peak 0.30 / 1.20 | Coder cho việc rõ ràng, có test |
| Claude Haiku 5.5 | `claude-haiku-5-5` | 0.10 / 0.50 | Ứng viên pilot: task nhỏ, triage, doc-analyst. Chưa có bằng chứng về chất lượng code |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | 2.00 / 10.00 | Designer, Coder task khó, Reviewer mặc định, Leader giai đoạn điều phối |
| Claude Opus 5.5 | `claude-opus-5-5` | 4.00 / 20.00 | Leader giai đoạn kiến trúc, review high/critical |
| Claude Fable 5.2 | `claude-fable-5-2` | 8.00 / 40.00 | Chỉ khi Opus đã thất bại có bằng chứng |

Dùng Claude Code qua gói thuê bao thì chi phí thực tế theo điều kiện gói, không phải bảng này. Chi phí thật còn phụ thuộc cache, số vòng sửa, lượt gọi công cụ.

## 3. Chọn model cho Coder theo từng task

Leader gán `agent`/`model` trong task của `plan.json` (nếu khác mặc định của app) và `risk` cho mọi task.

| Tiêu chí | Giao model rẻ (Flash) | Giao model tầm trung (Sonnet) | Thêm review mạnh (Opus) |
|---|---|---|---|
| Phạm vi | Một component/endpoint/màn hình | Nhiều file hoặc nhiều module | Contract dùng chung, nhiều app |
| Logic | CRUD, form, bảng, nối dữ liệu theo mẫu | Rule nhiều nhánh, transaction, đồng thời, idempotency | Tiền, quyền, trạng thái quan trọng |
| Độ rõ | Contract và test rõ | Còn vài điểm phải suy luận | (Làm rõ trước, không nâng model để đoán yêu cầu) |
| Bảo mật | Không chạm dữ liệu nhạy cảm | Có xác thực/truy cập dữ liệu | AuthN/AuthZ, thanh toán, PII, migration phá hủy → `risk: high/critical` |
| Kiểm chứng | Test chạy được ngay | Cần chuẩn bị thêm | Khó kiểm chứng, khó rollback |

Quy tắc:
1. **Tính chi phí trên mỗi task được chấp nhận, không phải giá token.** Mỗi vòng sửa tốn thêm một lượt Reviewer; task rẻ phải sửa 3 vòng thường đắt hơn task giao đúng model từ đầu.
2. Flash cho việc low/medium **có mẫu để bắt chước và có test**. Không giao Flash thiết kế lại domain, kiến trúc hay giao diện từ đầu.
3. Flash thất bại hai vòng có bằng chứng → Leader phân tích nguyên nhân (thiếu context? task quá lớn? sai model?) rồi giao lại cho model mạnh hơn hoặc tách task. Không retry vô hạn (framework giới hạn 3 vòng review).
4. Không nâng model khi nguyên nhân là môi trường, secret, dependency, test flaky hay yêu cầu chưa rõ.
5. Không hạ Reviewer hay bỏ test/security gate để tiết kiệm. `task review` từ chối Reviewer thấp hơn mức `risk` yêu cầu.

## 4. Frontend: thiết kế trước, ghép trang sau

Model rẻ viết giao diện từ đầu thường cho kết quả kém đẹp. Cách làm trong framework:

1. Task `role: "designer"` (model tầm trung–mạnh) tạo **nền bằng code**: design tokens, component nền, 1–2 trang mẫu dữ liệu giả, `docs/project/ui-guide.md`, ảnh chụp desktop/mobile trong `docs/project/ui-preview/`. Dùng UI kit đã chọn; chủ dự án nên cung cấp ảnh tham khảo hoặc Figma.
2. **Chủ dự án duyệt bằng mắt trước khi merge** (`task approve`). `task merged` từ chối nếu thiếu duyệt hoặc có commit mới sau khi duyệt.
3. Các task trang/màn hình (Coder rẻ) `depends_on` task thiết kế: ghép từ component có sẵn, nối API/websocket, xử lý loading/empty/error. `forbidden_paths` là thư mục tokens/component nền để Coder không tự thêm style mới.
4. Backend/Admin dùng chung nền qua `shared_paths` (ví dụ `packages/ui`): một task ghi tại một thời điểm.

## 5. Giảm chi phí mà không giảm chất lượng

- **Leader đổi model theo giai đoạn**: model mạnh cho Discovery/kiến trúc/kế hoạch; model tầm trung cho vòng điều phối; quay lại model mạnh khi gặp conflict kiến trúc hoặc task BLOCKED.
- **Brief gọn**: chỉ paths, AC, lệnh kiểm tra, tài liệu liên quan (framework tự sinh). Không dán cả repo hay log dài.
- **Tận dụng prompt cache**: giữ phần đầu prompt ổn định (`AGENTS.md`, guide của app).
- **Giờ chạy**: theo bản v2, giá Flash giờ peak gấp đôi off-peak và peak trùng giờ làm việc ở Việt Nam trong ngày thường (khoảng 08–11h, 13–17h). Việc dài có thể ra lệnh "triển khai" vào buổi tối hoặc cuối tuần. Cần kiểm tra lại lịch peak của nhà cung cấp.
- **Test chạy bằng test runner**; AI chỉ phân tích khi test fail.
- **Pilot trước khi chốt tỷ lệ**: chọn 5–8 task đại diện (CRUD, logic vừa, màn hình nhiều trạng thái, migration, tích hợp, bug khó, task bảo mật), chạy với các model khác nhau trên task tương đương (mỗi task một worktree). So sánh bằng `python3 scripts/agent_team.py report --by-model` (tỷ lệ qua review ngay vòng 1, số vòng review TB, conflict) cùng chi phí lấy từ Orca/provider. Framework **không** tự thu thập token/chi phí.

## 6. Quyền và giới hạn theo vai trò

Chi tiết và cơ chế chặn: `.agent-team/policies/git.md`, `.agent-team/policies/safety.md`.
- Leader không sửa code ứng dụng; Designer/Coder chỉ sửa trong `paths` của task; Reviewer chỉ đọc và chạy lệnh kiểm tra; không ai ngoài Leader merge PR vào `dev`.
- Model ID, giá, endpoint không được hardcode trong core; chỉ nằm trong `profile.json`.

## 7. Prompt mẫu để Leader đề xuất phân bổ cho dự án (Giai đoạn 2)

```text
Đọc docs/project/ (requirements, architecture, plan nháp) và AGENT_MODEL_ALLOCATION_GUIDE.md.
Đề xuất phân bổ cho dự án này, chờ tôi duyệt, chưa sửa profile.json:
1. Model cho team.roles: leader, leader_execution, designer, coder (và coder_overrides theo app), reviewer, reviewer_by_risk, bug_analyzer.
2. Với từng task trong kế hoạch: risk và model Coder (nếu khác mặc định), kèm lý do ngắn.
3. Model ID phải lấy từ `opencode models` và `orca agent installed`; ghi NEEDS_VALIDATION cho ID chưa xác minh.
4. Tách rõ: đã xác minh / mới là đề xuất / chưa cấu hình.
5. Nêu rủi ro và kế hoạch pilot (task nào, đo gì).
```

## 8. Checklist trước khi chạy thật

- [ ] `profile.json` đã đặt model cho mọi vai trò (hoặc chủ dự án chấp nhận WARNING của `doctor`).
- [ ] Model ID đã xác minh qua `opencode models` / Orca; provider đã đăng nhập; model hỗ trợ tool calling.
- [ ] Reviewer khác model với Coder; `reviewer_by_risk` đã đặt cho `high`/`critical`.
- [ ] Mọi task có `risk`; task giao diện có Designer đi trước và chủ dự án đã sẵn sàng duyệt.
- [ ] Đã lên kế hoạch pilot và biết cách đọc `report --by-model`.

## 9. Nguồn tham khảo (kiểm tra lại trước khi dùng)

Anthropic Models overview và Pricing; Claude Code docs; DeepSeek Models & Pricing; DeepSeek ↔ OpenCode integration; OpenCode Models (https://opencode.ai/docs/models/).








================================

Phần này là Promt khi mẫu khi bị ngắt công việc giữa chừng.chỉ ghi vào file để dễ nhớ không cần dùng đến ghi chưa yêu cầu:

Tiếp tục dự án. Đọc AGENTS.md, chạy doctor và report, làm theo .agent-team/workflows/recovery.md.
Worker dừng vì provider hết credit; tôi đã nạp tiền (hoặc đã đổi model trong profile.json).
Đối chiếu sổ task với Orca và PR trên GitHub, báo tôi tình trạng từng task, rồi mới dispatch lại.
