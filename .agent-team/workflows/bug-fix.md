# Bug và feedback của chủ dự án

Bug cũng là task (`type: "bug"`) và đi qua cùng vòng lặp 02/03. Không có lifecycle riêng.

1. **Tiếp nhận** (Leader): ghi bước tái hiện, expected, actual, môi trường, ảnh hoặc log (đã che secret), app bị ảnh hưởng. Kiểm tra trùng với task hoặc bug đang mở.
2. **Nguyên nhân rõ** → tạo task bug trong `plan.json`:
   - `bug.steps_to_reproduce/expected/actual`.
   - AC bắt buộc gồm "kịch bản gốc không còn lỗi" và "có test chống tái phát".
   - Chạy `plan check` rồi `plan import`.
3. **Nguyên nhân chưa rõ** → dispatch `bug-analyzer` (chỉ đọc) qua Orca với brief bug. Có kết quả thì tạo task fix như bước 2.
4. **Mức độ:**
   - S0: mất dữ liệu, bảo mật, sập. Báo chủ dự án ngay và ưu tiên `critical`.
   - S1: chặn luồng chính.
   - S2: suy giảm, có cách tránh.
   - S3: nhỏ hoặc giao diện.
5. **Review** phải xác nhận test tái hiện bug fail trước khi sửa và pass sau khi sửa (nếu khả thi).
6. **Đóng:** chỉ khi MERGED và kịch bản gốc được kiểm tra lại trên `dev` (hoặc staging).

Feedback UX/UI từ chủ dự án: ghi thành task `feature`/`chore` có AC rõ, không sửa tay trên `dev`.
