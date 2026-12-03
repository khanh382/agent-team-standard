# Phân tích lỗi merge — {{task_id}} (vòng {{round}})

Role: reviewer
Mode: B — merge/conflict analysis
Task ID: {{task_id}}
PR: {{pr_url}}
Branch task: `{{branch}}` → nhánh tích hợp `{{integration_branch}}`
Lỗi merge ghi nhận: {{conflict_note}}

Đọc trước: `.agent-team/prompts/reviewer.md` (Chế độ B), `.agent-team/policies/git.md` §5

## Acceptance criteria của task (để hiểu ý định)
{{acceptance_criteria}}

## Bàn giao
Ghi `.agent-team/review-reports/{{task_id}}-conflict-r{{round}}.md` theo `.agent-team/templates/conflict-analysis.md`. Phải chạy `git merge --abort` sau khi phân tích. Không commit, không push.
`worker_done` gồm đường dẫn tuyệt đối của file phân tích và có/không `escalate`.
