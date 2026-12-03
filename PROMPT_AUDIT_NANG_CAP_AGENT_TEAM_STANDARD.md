# PROMPT — AUDIT & NÂNG CẤP AGENT TEAM STANDARD (REUSABLE FRAMEWORK)

Bạn là **Principal Software Architect, Agent Systems Architect và Engineering Director**. Hãy audit và lập kế hoạch nâng cấp repository hiện tại thành một **Reusable Enterprise Agent Team Framework** — bộ khung vận hành dùng chung cho một đội Agent Teams có thể phát triển liên tục nhiều dự án phần mềm khác nhau.

## 1. Nguồn đầu vào

Chỉ sử dụng hai nguồn trong root:

1. Toàn bộ repository `agent-team-standard` hiện tại — phản ánh trạng thái triển khai thực tế.
2. `Update_Khung_Agent_Team_Code_Monorepo.md` — Upgrade Requirements chính thức.

Đọc toàn bộ tài liệu và audit toàn bộ repository, bao gồm hidden directories, code, scripts, configs, schemas, prompts, workflows, policies, adapters, tests và Git state. Không giả định tồn tại tài liệu yêu cầu thứ hai.

## 2. Bản chất framework — yêu cầu bắt buộc

Đây là framework dùng chung cho **nhiều dự án**, không phải bộ khung được thiết kế cố định cho một sản phẩm, domain, ngành nghề, stack hay cấu trúc ứng dụng cụ thể.

Framework Core chỉ định nghĩa cách Agent Team làm việc: governance, roles/capabilities, task lifecycle, planning contract, orchestration contract, context, permissions, review, QA, integration, recovery và observability.

Mỗi dự án cụ thể phải được tùy biến ở Project Profile/Overlay hoặc extension riêng, bao gồm những phần phù hợp như:
- Business/domain requirements và product specifications.
- Architecture, stack, repository mode, application/module map.
- Coding conventions, API/data/event contracts.
- Role/capability needs và team composition.
- Runtime/model routing, permissions và tool integrations.
- Test strategy, QA gates, CI/CD và delivery configuration.

Không hardcode các nội dung này vào Core. Không tạo sẵn module nghiệp vụ/backend/frontend/admin hoặc schema sản phẩm khi project chưa yêu cầu. Không cố định số lượng Worker, role mix, model hay runtime. Team phải được tổ chức động theo task, dependency, risk, capability, quota và resource limits.

Cho phép mở rộng qua config, schema extension, adapter, plugin/hook hoặc project-owned skills/docs có contract, version, validation và permissions. Không fork/sửa Core chỉ để phục vụ một dự án riêng nếu Project Profile/extension đáp ứng được.

Monorepo là pattern mặc định/ưu tiên khi các ứng dụng thuộc cùng một sản phẩm và cần quản lý chung; không ép tất cả dự án vào một cây thư mục cố định. Phải hỗ trợ repository hiện hữu, single-app và multi-repo khi có lý do hợp lệ.

## 3. Luồng chỉ huy mặc định — không được đảo vai trò

Operating profile mặc định là **`ORCA_MANAGED`**. Mỗi execution Run chỉ có đúng một authoritative orchestrator: Orca.

Luồng bắt buộc:

**Project Owner → Claude Code Leader → Orca → Agent Team/Workers → Review & QA → Orca → Leader**

Phân quyền cụ thể:

### Claude Code Leader — Planning / Command Authority
- Nhận yêu cầu và tài liệu từ chủ dự án.
- Phân tích, discovery, làm rõ yêu cầu và đề xuất/thiết kế kiến trúc.
- Lập project/milestone/epic/task plan, dependency DAG, priority, acceptance criteria, role/capability needs, test strategy và execution constraints.
- **Gửi kế hoạch và chỉ thị thực thi cho Orca.** Đây là cách Leader ra lệnh để Orca điều phối Team.
- Theo dõi các decision gates, nhận status/evidence, xử lý blocker và quyết định các thay đổi vượt phạm vi vận hành.
- Không tự bypass Orca để dispatch Worker, quản lý Session hoặc Worktree trong operating profile này.

### Orca — Sole Execution Orchestrator
- Tiếp nhận, xác thực và thực thi kế hoạch/chỉ thị từ Leader.
- Kiểm tra readiness, dependency, policy, permission, quota, capability và runtime availability.
- Tổ chức team, chọn Worker phù hợp trong routing policy, cấp session/worktree và dispatch task.
- Quản lý task execution/lifecycle, concurrency, heartbeat, timeout, retry, cancellation, checkpoint, handoff và result collection.
- Điều phối independent review, QA và Merge Queue theo policy.
- Gửi trạng thái, evidence, blocker và các vấn đề cần quyết định trở lại Leader.
- Chỉ tự quyết các chi tiết vận hành nằm trong kế hoạch và policy đã được duyệt. Không tự thay đổi product scope, business requirements, kiến trúc, API/data contract hoặc acceptance criteria.

### Workers / Reviewer / QA
- Chỉ thực hiện task được Orca dispatch theo Task Contract.
- Không tự khởi tạo orchestrator/team cạnh tranh, tự đổi scope/owner/dependency hoặc merge trực tiếp vào `dev`.
- Reviewer độc lập với Coder theo policy.
- QA dùng test runner deterministic; không gọi AI cho từng test case đã có.

Không để Claude Code, OpenCode, Superpowers hoặc runtime khác đồng thời quản lý cùng Run. Chỉ thay operating profile khi chủ dự án phê duyệt, có adapter, conformance tests và migration rõ ràng.

## 4. Nguyên tắc kiến trúc và bảo toàn

- Nâng cấp repository hiện có; không rewrite toàn bộ hoặc đổi tên/sắp xếp thư mục chỉ vì thẩm mỹ.
- Giữ các thành phần đang tốt và tương thích; không xóa file/config trước khi đánh giá tác động.
- Không duplicate policy, schema, workflow hoặc source of truth.
- Phân định Framework Core, Project Profile/Overlay, Runtime Adapter và Environment Configuration.
- Orca là orchestrator mặc định nhưng Core không được phụ thuộc cứng vào implementation nội bộ của Orca; tích hợp qua adapter contract.
- Superpowers là skill/methodology layer, không thay governance/lifecycle/orchestration của framework.
- Playwright CLI/Skills, Playwright Test và MCP có vai trò riêng; kiểm tra cài đặt/capability thực tế.
- `dev` là integration/review branch; Worker không push trực tiếp, không force-push và không sửa trực tiếp `dev`.
- Tích hợp qua một Merge Queue logic; candidate phải được kiểm tra trên `dev` mới nhất. Chỉ auto-merge khi Review, QA và các Quality Gate bắt buộc pass và evidence còn hiệu lực.
- Không thêm business logic, stack, vendor hoặc deployment provider cố định vào Core.
- Không tự thêm database, queue, scheduler, dashboard hoặc service nếu chưa có use case, contract và acceptance criteria.
- Phân biệt `DESIGNED`, `IMPLEMENTED`, `CONFIGURED`, `VALIDATED`, `OPERATIONAL`; không tuyên bố 24/7 chỉ dựa trên prompt hoặc tài liệu.
- Không thêm quy trình promote `dev` lên `main`/production vào phạm vi nâng cấp.

## 5. Các giai đoạn audit

### Phase A — Repository Discovery & Baseline

- Xác minh Git status, branch, commit và working tree; không thay đổi trạng thái Git.
- Kiểm kê toàn bộ cây thư mục, hidden files, code, configs, schemas, prompts, workflows, policies, templates, adapters, scripts và tests.
- Đọc entry points (`README.md`, `AGENTS.md`, `CLAUDE.md` nếu có) và các file quan trọng.
- Truy vết execution flow thực tế từ Leader tới Orca, Orca tới Worker, Review/QA và integration.
- Chạy baseline validation/tests hiện có khi an toàn; ghi command, exit code và kết quả. Không sửa code để làm baseline pass.

### Phase B — Requirement Traceability & Gap Analysis

Đối chiếu toàn bộ các mục trong v3 với repository. Phân loại từng yêu cầu:

- `EXISTS`: có implementation thực tế và evidence.
- `PARTIAL`: chỉ có một phần hoặc thiếu enforcement/test.
- `MISSING`: chưa có.
- `CONFLICT`: mâu thuẫn với cấu trúc, code hoặc policy hiện tại.
- `NOT_APPLICABLE`: không áp dụng, có giải thích.

Không đánh dấu `EXISTS` chỉ vì có Markdown/JSON. Phải kiểm tra code path, adapter integration, runtime capability và test evidence. Đặc biệt audit tính tái sử dụng, project overlays, dynamic team composition, Leader→Orca command flow và exactly-one-orchestrator.

Mỗi finding phải có requirement reference, current state, path/code evidence, severity/priority, impact, recommended action và verification method.

### Phase C — Target Architecture

Đề xuất kiến trúc đích, tối thiểu làm rõ:
- Framework Core vs Project Profile/Overlay vs Runtime/Environment Configuration.
- Leader Planning/Command Authority vs Orca Execution Orchestration Authority.
- Exactly one orchestrator per Run.
- Project bootstrap/discovery/configuration và extension mechanism.
- Dynamic roles, Worker pool, capability-based routing.
- Task lifecycle, DAG, ownership, queue, state persistence và recovery.
- Context package, checkpoint, handoff và source of truth.
- Git/Worktree isolation, Review, QA evidence và Merge Queue.
- Safety/permissions/approval, observability và cost/resource controls.

Chỉ rõ phần đã có, phần cần nâng cấp, phần cần bổ sung và phần có thể để P2. Không vẽ kiến trúc chỉ đẹp trên tài liệu mà không có đường triển khai/kiểm chứng.

### Phase D — Migration Plan & Approval

Lập kế hoạch P0/P1/P2 theo dependency thực tế. Mỗi work package phải có mục tiêu, files dự kiến sửa/thêm, dependency, acceptance criteria, tests, rủi ro tương thích và rollback/migration nếu cần.

Trả kết quả theo thứ tự:
1. Executive Summary.
2. Repository Inventory.
3. Current Architecture và execution flow thực tế.
4. Baseline test/validation evidence.
5. Requirement Traceability Matrix.
6. Gap Analysis và severity/priority.
7. Conflict/decision log.
8. Target Architecture.
9. Target Repository Structure — chỉ gồm file/thư mục có trách nhiệm rõ.
10. P0/P1/P2 Migration Plan.
11. File Change Plan: keep/update/add/remove + rationale.
12. Acceptance Criteria & Validation Strategy.
13. Các quyết định cần chủ dự án phê duyệt.

## 6. Giới hạn lần chạy này

**Chỉ được thực hiện Phase A–D. Không được chỉnh sửa repository trong lần chạy này.**

Không tạo/sửa/xóa/đổi tên file; không format/refactor; không cài package; không tạo database/service/queue; không thay đổi Orca/Claude Code/OpenCode/Superpowers settings; không checkout branch, commit, push, merge, rebase hoặc tạo/xóa worktree.

Sau khi hoàn thành báo cáo, dừng và chờ chủ dự án phê duyệt. Chỉ sau khi được duyệt mới triển khai từng phase, có review/test/evidence độc lập và cập nhật tài liệu đồng bộ.

**Ưu tiên cao nhất:** Framework phải tái sử dụng được cho nhiều dự án mà không hardcode sản phẩm; Leader phải chỉ đạo Orca; Orca phải là orchestrator duy nhất điều phối Agent Team trong profile mặc định; mọi năng lực được tuyên bố phải có implementation và evidence tương ứng.
