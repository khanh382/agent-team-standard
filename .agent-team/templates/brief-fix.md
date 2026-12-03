# Sửa theo review — {{task_id}} (vòng {{round}})

Role: {{role}}
Task ID: {{task_id}}
Branch: `{{branch}}`

Reviewer yêu cầu thay đổi tại head `{{head_sha}}`. Báo cáo đầy đủ: `{{report_path}}`

## Findings cần xử lý
{{findings}}

Chỉ sửa các finding trên, trong phạm vi task. Chạy lại:
{{commands}}

Push (không force) rồi `worker_done`: head SHA mới, xử lý từng finding ra sao, lệnh test và kết quả.
