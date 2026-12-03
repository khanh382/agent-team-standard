# Task {{task_id}} — {{title}}

Role: coder
Task ID: {{task_id}}
App: {{app}} (`{{app_path}}`)
Branch: `{{branch}}` (base: `{{base}}`)
Priority: {{priority}}

Đọc trước: `AGENTS.md`, `.agent-team/prompts/coder.md`, `{{app_guide}}`

## Mục tiêu
{{objective}}

## Paths được sửa
{{paths}}

## Không được sửa
{{forbidden_paths}}

## Acceptance criteria
{{acceptance_criteria}}

## Test cần có / cần chạy
{{test_plan}}

## Lệnh kiểm tra bắt buộc trước khi báo xong
{{commands}}

## Tài liệu tham chiếu
{{context_refs}}

## Phụ thuộc đã merge
{{depends_on}}
{{bug}}
## Ghi chú
{{notes}}

## Bàn giao
Push `{{branch}}` (không force), rồi `worker_done` theo `.agent-team/templates/worker-report.md`, có **head SHA**.
Không merge, không mở PR, không tạo worktree hoặc agent khác. Vướng mắc thì `orca orchestration ask`.
