# Review {{task_id}} — {{title}} (vòng {{round}})

Role: reviewer
Mode: A — code review
Task ID: {{task_id}}
App: {{app}} (`{{app_path}}`)
Branch review: `{{review_branch}}` tạo từ `origin/{{branch}}`
Head SHA cần review: `{{head_sha}}`
Base: `{{base}}`

Đọc trước: `AGENTS.md`, `.agent-team/prompts/reviewer.md`, `{{app_guide}}`

## Mục tiêu task
{{objective}}

## Acceptance criteria
{{acceptance_criteria}}

## Paths của task (ngoài các path này thì là ngoài scope)
{{paths}}

## Lệnh kiểm tra phải tự chạy
{{commands}}

## Tài liệu tham chiếu
{{context_refs}}

## Ghi chú của Leader (tùy chọn, xóa nếu không dùng)
- CI đã xanh trên đúng Head SHA (link/ID run): <điền nếu có — Reviewer được bỏ qua full test/build>
- Vòng ≥ 2 (delta review): Previous SHA `<sha>`, report vòng trước `<đường dẫn>`, finding còn mở `<F-xx…>`

## Bàn giao
Ghi report theo `.agent-team/templates/review-report.md` vào `.agent-team/review-reports/{{task_id}}-r{{round}}.md`. Không commit, không push, không sửa code.
`worker_done` gồm: verdict (`pass`/`changes`), tests (`pass`/`fail`), head SHA đã review, đường dẫn tuyệt đối của report.
