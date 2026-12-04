# UNIVERSAL EXECUTION & COST OPTIMIZATION GUIDE

> **Mục đích:** Quy chuẩn vận hành thống nhất cho Agent Team phát triển phần mềm, tập trung kiểm soát **khối lượng công việc mỗi lần gọi Agent, kích thước task, phạm vi kiểm chứng, vòng lặp review, phối hợp Git/CI, xử lý gián đoạn và chi phí**.
>
> **Độc lập runtime & model:** Áp dụng được cả khi có Orca lẫn khi chạy tự động không có Orca. Tài liệu này không ép buộc model hay provider cụ thể cho từng vai trò.

---

## 0. Nguyên tắc nền tảng & Định nghĩa hoàn thành

Tối ưu **chi phí trên mỗi thay đổi được chấp nhận**, không tối ưu số lượt gọi, số task hoàn thành trên giấy hay tốc độ tạo code thô.

1. **Plan trước, code sau:** Không dispatch task thiếu phạm vi, đầu ra, tiêu chí nghiệm thu và cách kiểm chứng.
2. **Task nhỏ, độc lập, kiểm chứng được:** Không gộp nhiều domain chỉ để giảm số task.
3. **Script làm việc xác định được; Agent làm việc cần suy luận:** Kiểm kê route/test, lint, typecheck, test, build và pixel diff phải ưu tiên tự động hóa.
4. **Một nguồn sự thật cho trạng thái:** Task state, commit SHA, report và kết quả CI phải lưu bền vững ngoài hội thoại.
5. **Review độc lập & theo delta:** Người/Agent viết không tự duyệt; vòng đầu review toàn diện, các vòng sau tập trung vào delta, finding mở và vùng ảnh hưởng.
6. **Không hạ chuẩn để tiết kiệm:** Cắt công việc trùng lặp, không bỏ test bắt buộc, security, data integrity hay acceptance criteria.
7. **Có giới hạn & ngắt mạch:** Mọi retry hoặc vòng sửa phải có điều kiện, giới hạn và phân tích nguyên nhân gốc khi kẹt.
8. **Đo trước, tối ưu sau:** Mọi thay đổi quy trình phải có baseline và số liệu so sánh trước/sau.

### 0.1. Định nghĩa `DONE`

Một task chỉ đạt `DONE` khi đủ tất cả các điều kiện sau (không đánh đồng với `code complete`, `review passed` hay `merged`):

- Đạt toàn bộ acceptance criteria có bằng chứng.
- Đã xử lý đủ các mục inventory bắt buộc (hoặc có ngoại lệ được phê duyệt rõ ràng).
- Không còn finding `BLOCKER` hoặc `MAJOR` chưa đóng.
- Reviewer độc lập đã approve đúng commit SHA.
- Required CI đã pass trên commit được merge; branch, worktree, report và task state đã cập nhật sạch sẽ.

---

## 1. Phân rã Task, Ngưỡng kích thước & Xử lý Task lớn

### 1.1. Chia task theo đơn vị nghiệp vụ

Chia task theo **domain, luồng nghiệp vụ hoặc nhóm màn hình/route độc lập** có thể nghiệm thu riêng; không chia máy móc theo số lượng file hay gộp nhiều module độc lập chỉ vì cùng milestone.

### 1.2. Ngưỡng cảnh báo kích thước task (Khởi điểm tham chiếu)

| Tiêu chí | Bình thường | Cảnh báo | Cần chia nhỏ hoặc có phê duyệt |
| :--- | :--- | :--- | :--- |
| Domain nghiệp vụ | 1 | 2 | > 2 |
| File code nghiệp vụ dự kiến | <= 15 | 16–30 | > 30 |
| Dòng diff code nghiệp vụ ước tính | <= 2.000 | 2.001–5.000 | > 5.000 |
| Nhóm route/API độc lập | 1 | 2 | > 2 |
| Nhóm màn hình độc lập | 1–3 | 4–5 | > 5 |
| App/hệ thống bị ảnh hưởng | 1 | 2 | > 2 |

- **Loại trừ khỏi ngưỡng dòng/file thông thường:** Vendor, generated code, snapshot, lockfile, bulk migration hoặc refactor diện rộng có chủ đích.
- **Ngoại lệ (`decomposition_exception`):** Chỉ chấp nhận khi ghi rõ lý do không thể tách, rủi ro, cách kiểm thử và người phê duyệt; **không dùng để hợp thức hóa task gom nhiều domain**.

### 1.3. Điều kiện chuyển sang `READY`

Task chỉ được `READY` khi có đủ: mục tiêu, in-scope/out-of-scope, file/route/domain liên quan, input/output/contract, dependency, acceptance criteria kiểm chứng được, test plan, inventory (nếu là port/parity), risk level và lệnh/cách lấy bằng chứng.

### 1.4. Tách / cắt nhỏ các task lớn đã tồn tại

Nếu một task hiện hữu trong backlog hoặc đang `IN_PROGRESS` / `BLOCKED` quá lớn hoặc kẹt nhiều vòng review:
- Tách thành các sub-task nhỏ hơn theo domain/luồng, gắn liên kết truy vết (`split_from` / `superseded_by`).
- Đóng hoặc dọn worktree/nhánh cũ không còn dùng, giữ lại phần công việc/commit hợp lệ đã làm được.

---

## 2. Inventory & Kiểm soát Parity

Áp dụng bắt buộc cho các task porting, migration, clone, rewrite hoặc thay thế hệ thống cũ:

1. **Sinh inventory trước khi code:** Liệt kê route/method/auth, schema, file/case test gốc, event/job, DB/migration, permission, UI state/page hoặc tích hợp liên quan bằng script/công cụ trước khi giao task.
2. **Trạng thái từng mục:** Chỉ dùng một trạng thái rõ ràng: `PENDING` | `IN_PROGRESS` | `PORTED` | `DEFERRED` | `NOT_APPLICABLE` | `BLOCKED`.
3. **Cấm đánh lừa trạng thái:** `it.todo`, `test.skip`, `describe.skip`, placeholder hoặc route trả stub không được coi là `PORTED`. Mọi `PORTED` phải có bằng chứng (file/symbol, test ID, kết quả test, diff/artifact); mọi `DEFERRED` phải có lý do, phạm vi ảnh hưởng, người duyệt và milestone/issue đích.
4. **Gate chuyển `READY`:** Task thuộc nhóm port/parity thiếu inventory rõ ràng không được đưa vào `READY`.

---

## 3. Task Contract & Quy tắc thực thi

Mỗi task cần có contract thống nhất gồm: `task_id`, `title`, `objective`, `scope` (`in`/`out`), `dependencies`, `contracts` (`inputs`/`outputs`), `inventory`, `acceptance_criteria`, `tests`, `risk`, `constraints` (`allowed_paths`, `forbidden_paths`, `no_dependency_changes`), `deliverables` và `stop_conditions`.

Khi thực thi, Agent phải:
- Chỉ sửa trong phạm vi được phép; không tự ý đổi contract chung, dependency/lockfile hay cấu hình CI ngoài scope.
- Không tự nhận pass acceptance criteria nếu thiếu bằng chứng.
- Dừng và chuyển `BLOCKED` khi thiếu quyết định/dependency, gặp contract mâu thuẫn, lỗi bảo mật/dữ liệu hoặc phát hiện việc ngoài scope (ghi nhận phát hiện và chờ cập nhật contract/task mới).

---

## 4. Phối hợp song song, Context & Đọc Repo

1. **Chạy song song an toàn:** Chỉ chạy song song các task độc lập về dependency, không tranh chấp file/contract/migration. Không tăng số worker đồng thời khi tỷ lệ conflict/rework còn cao.
2. **Context gọn & đúng việc:** Chỉ gửi Task Contract, tài liệu/contract liên quan trực tiếp, file/symbol liên quan, finding/decision cần thiết và test evidence. Không nhét toàn bộ lịch sử chat, toàn bộ cây repo, log thô dài hoặc toàn bộ bộ ảnh UI vào prompt.
3. **Đọc repo có chọn lọc:** Dùng `rg`, `git grep`, symbol search và line range; không đọc trọn file lớn khi chỉ cần một phần; cấm quét sâu vào `node_modules`, `dist`, `.next`, `coverage` hoặc build/vendor trừ khi nhiệm vụ yêu cầu.

---

## 5. Phân tầng Test, CI sớm & UI Parity

### 5.1. Phân tầng chạy Test & Tránh chạy trùng

- **Coder:** Chạy static checks (`lint`, `typecheck`, `format`) và **affected tests** trước khi bàn giao.
- **Reviewer:** Kiểm tra evidence, chỉ chạy thêm test trọng yếu/mục tiêu khi cần; không lặp lại toàn bộ test suite nếu CI đã chạy trên đúng commit SHA.
- **CI / Gate cuối / Nightly:** Chạy đầy đủ kiểm tra bắt buộc và full regression theo chính sách merge. Mọi kết quả test phải gắn đúng commit SHA, lệnh chạy và exit code.
- **Test bị thiếu/làm yếu:** Test gốc bắt buộc chưa port, `todo`/`skip` trái phép, xóa test để xanh CI, làm yếu assertion hoặc mock che lấp hành vi thật đều phải bị coi là finding.

### 5.2. CI sớm & UI Visual Regression

- **Mở Draft PR / chạy CI sớm:** Đẩy nhánh/mở draft PR sớm để CI chạy song song với review, phát hiện lỗi môi trường/build sớm.
- **UI Parity tiết kiệm tài nguyên:** Chuẩn hóa viewport/theme/fixture; chạy script pixel/image diff tự động để lọc nhiễu và **chỉ gửi ảnh/vùng bị lệch đáng kể** cho Reviewer (lưu full artifact bên ngoài). Phân loại mức kiểm tra UI theo độ quan trọng của màn hình/luồng thay vì áp cứng pixel-perfect cho mọi trang.

---

## 6. Incremental Review & Giới hạn vòng lặp

1. **Vòng 1 — Full Review:** Đối chiếu toàn bộ diff với acceptance criteria, inventory, scope, logic, bảo mật, contract và test evidence; xuất danh sách finding có ID (`F-01`...), mức độ (`BLOCKER` | `MAJOR` | `MINOR` | `NIT`) và trạng thái (`OPEN` | `FIXED_PENDING_VERIFY` | `VERIFIED` | `ACCEPTED_EXCEPTION`).
2. **Vòng 2+ — Delta Review:** Chỉ nhận previous SHA, new head SHA, previous report, danh sách finding chưa đóng và diff `prev_sha..new_sha`. Xác minh finding cũ, kiểm tra code mới/thay đổi và vùng ảnh hưởng trực tiếp. **Không review lại toàn bộ diff từ đầu** trừ khi đổi kiến trúc/contract nền tảng, conflict/rebase thay đổi diện rộng, sai giả định review trước hoặc có yêu cầu audit/bảo mật đặc biệt.
3. **Giới hạn vòng & Ngắt mạch:** Giới hạn mặc định 3 vòng review; không tự tăng max rounds để ép pass. Nếu sau R3 vẫn chưa pass (hoặc lặp lại cùng một lỗi logic), dừng vòng lặp tự động, ghi nhận `BLOCKED` kèm phân tích nguyên nhân gốc để tách task, sửa spec/contract, tạo bug task hoặc escalate.

---

## 7. Git, Worktree, Lockfile & Merge

1. **Nhánh & Worktree cô lập:** Mỗi task chạy trên nhánh/`git worktree` riêng, commit gắn task ID, không force-push bừa bãi lên nhánh chung. Dọn/prune worktree ngay sau khi task merge hoặc không còn dùng.
2. **Dependency & Lockfile:** Không để task feature sửa dependency/lockfile tùy tiện; tách riêng khi có lý do/phê duyệt và luôn dùng `--frozen-lockfile` trong CI/clean checkout.
3. **Merge & Conflict:** Ưu tiên merge queue hoặc thứ tự merge rõ ràng; hạn chế merge/rebase `dev` lặt vặt giữa chừng. Khi có conflict, xử lý và kiểm tra phần conflict + vùng/test bị ảnh hưởng.
4. **Gate trước merge:** Chỉ merge khi Reviewer độc lập approve đúng SHA, không còn `BLOCKER`/`MAJOR` mở, inventory/AC có bằng chứng, required CI pass và nhánh sạch.

---

## 8. Retry, Chuyển đổi Provider/Model, Recovery & Bảo mật

1. **Retry có kiểm soát:** Chỉ retry lỗi tạm thời (`429`/rate limit, timeout, lỗi mạng/provider thoáng qua) với backoff/jitter, timeout và giới hạn retry rõ ràng (mặc định tối đa 2–3 lần). Không retry tự động khi lỗi logic, sai contract, thiếu quyền hoặc fail test do code.
2. **Chuyển đổi Provider/Model giữa chừng (Failover):** Khi phải đổi provider/model do rate limit, hết hạn mức hoặc lỗi nhà cung cấp ngay trong task đang làm dở:
   - Ghi nhận sự kiện chuyển đổi (`from` -> `to`, lý do, thời điểm, commit/SHA hiện tại).
   - Tạo handoff ngắn gọn gồm trạng thái task, SHA/diff hiện có, finding/lỗi gần nhất và các bước còn lại; lưu ý lượt gọi đầu ở nguồn mới có thể không giữ được prompt cache từ nguồn cũ.
3. **Heartbeat, Lease & Recovery:** Dùng backoff khi polling, không đánh thức Agent khi không có thay đổi trạng thái. Khi restart hoặc sập giữa chừng, khôi phục từ persisted state + Git/worktree/SHA thực tế, dọn tiến trình/worktree kẹt, ghi log recovery và không chạy trùng dispatch chưa rõ trạng thái.
4. **Bảo mật:** Tuyệt đối không đưa secret/key/PII hay `.env` vào prompt, log hoặc git; thay đổi auth/quyền/thanh toán/migration phải đánh dấu rủi ro cao và có kiểm thử từ chối truy cập trái phép.

---

## 9. Telemetry, Ngân sách & Kiểm soát độ phình dữ liệu

1. **Ghi nhận theo dispatch & vòng chạy:** Lưu tối thiểu `dispatch_id`, `task_id`, `agent_role`, `runtime`, `provider`, `model`, `review_round`, `input_tokens`, `output_tokens`, `cache_read_tokens`, `cache_write_tokens`, `latency_ms`, `retry_count`, `status`, `estimated_cost`, thời điểm bắt đầu/kết thúc (ghi rõ `estimated` hoặc `null` nếu runtime/provider không trả số liệu thật, không bịa số chính xác).
2. **Báo cáo & KPI:** Tổng hợp được theo task, vòng review, vai trò, model/provider và **chi phí trên mỗi task được chấp nhận / PR được merge**, đi kèm review rounds/task, first-pass rate, rework/conflict rate và chất lượng sau merge (defect/rollback).
3. **Ngân sách theo task & theo đợt/khung giờ:** Đặt ngưỡng cảnh báo và dừng cho cả **từng task** lẫn **đợt chạy / khung thời gian / hạn mức định kỳ** (ví dụ cảnh báo ở 70%–90%, dừng các task không thiết yếu ở 100% trừ khi có phê duyệt).
4. **Giữ Brief & Report cô đọng:** Brief và report phải ngắn gọn, có cấu trúc, chỉ dẫn file/symbol/SHA/artifact liên quan và finding mở; không dán log dài hoặc diff khổng lồ lặp lại qua từng vòng.

---

## 10. Checklist nhanh & Mẫu báo cáo chuẩn

### 10.1. Checklist trước Dispatch & Merge
- **Trước dispatch:** Scope/AC rõ, không gộp domain thừa, đủ dependency/contract, có inventory (nếu port/parity), có test plan & risk/stop conditions, không xung đột path.
- **Trước bàn giao review:** Chỉ sửa đúng scope, static checks + affected tests pass gắn SHA, inventory cập nhật (không `todo`/`skip` trái phép), có Worker Report.
- **Trước merge:** Approve đúng SHA, không còn `BLOCKER`/`MAJOR` mở, inventory/AC đạt, required CI pass, dọn worktree/cập nhật state.

### 10.2. Mẫu Worker Report (Cô đọng)
```markdown
# Worker Report — <TASK_ID>
- Status: DONE | BLOCKED | FAILED | Base SHA: <sha> | Head SHA: <sha>
- Scope & Changes: <files/modules, out-of-scope: none/details>
- Acceptance Criteria & Inventory: <AC pass/fail + inventory status/evidence/exceptions>
- Tests & CI: <commands/affected/full + SHA + pass/fail>
- Blockers / Handoff: <open issues, risks, key files/symbols for reviewer>
```

### 10.3. Mẫu Review Report (Cô đọng)
```markdown
# Review Report — <TASK_ID> (Round <N>: FULL | DELTA | FINAL)
- SHAs & Delta: Base <sha> | Reviewed <sha> | Range <prev..new>
- Previous Findings: <F-ID: VERIFIED | OPEN | ACCEPTED_EXCEPTION>
- New Findings: <F-ID | Severity | File/Line | Issue | Required Fix>
- Evidence & Decision: <tests/parity/UI diff + APPROVED | CHANGES_REQUESTED | BLOCKED>
```
