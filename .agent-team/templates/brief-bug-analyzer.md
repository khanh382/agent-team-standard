# Phân tích bug — {{task_id}} — {{title}}

Role: bug-analyzer
Task ID: {{task_id}}
App nghi ngờ: {{app}} (`{{app_path}}`)

Đọc trước: `AGENTS.md`, `.agent-team/prompts/bug-analyzer.md`

## Mô tả
{{objective}}
{{bug}}
## Tài liệu tham chiếu
{{context_refs}}

Chỉ đọc, không sửa code, không commit. `worker_done` gồm: kết quả tái hiện, nguyên nhân (kèm file:dòng và độ tin cậy), đề xuất paths, AC và test.
