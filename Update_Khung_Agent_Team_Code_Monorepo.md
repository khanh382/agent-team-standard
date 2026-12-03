# YÊU CẦU NÂNG CẤP AGENT TEAM STANDARD
## Enterprise Agent Development Framework — Reusable Agent Team Operating Framework

- **Tài liệu:** Yêu cầu nâng cấp bộ khung `agent-team-standard`
- **Mục tiêu:** Xây dựng một bộ khung vận hành Agent Team có thể tái sử dụng để tiếp nhận, phát triển, kiểm thử, tích hợp và bàn giao liên tục nhiều dự án phần mềm khác nhau.
- **Bản chất sản phẩm:** Đây là **framework/operating system dùng chung cho đội Agent**, không phải bộ source code, cấu hình hay quy trình nghiệp vụ được thiết kế cố định cho một sản phẩm cụ thể.
- **Phạm vi:** Chỉ chuẩn hóa framework, governance, workflow, orchestration contract, runtime adapter, context, quality, safety, observability và khả năng phục hồi.
- **Không thuộc phạm vi:** Định nghĩa sẵn nghiệp vụ, domain, UX/UI, module, database, API, stack, kiến trúc ứng dụng hoặc logic của bất kỳ sản phẩm cụ thể nào. Những nội dung đó được cung cấp và cấu hình ở lớp Project Profile khi bắt đầu từng dự án.
- **Operating profile mặc định:** Chủ dự án giao yêu cầu cho Claude Code Leader; Leader phân tích, quyết định kế hoạch và chỉ đạo Orca thực thi điều phối; Orca là orchestrator duy nhất quản lý dispatch và lifecycle của Agent Team; các Worker/Reviewer/QA thực hiện nhiệm vụ theo phân công.
- **Nguyên tắc tương thích:** Tiếp tục hỗ trợ môi trường hiện tại: Orca làm môi trường điều phối/workspace, Claude Code làm Leader/Planner, OpenCode làm Coder/Reviewer và các công cụ QA độc lập. Không bắt buộc sử dụng DeepSeek Harness hoặc khóa cứng model/provider cụ thể.
- **Bổ sung phiên bản 4.0:** Chuẩn hóa quyền push của Worker trên task branch; phân công xử lý conflict; Merge Queue vào `dev`; kiểm thử trên deployment staging; human acceptance; và promotion có kiểm soát từ `dev` sang `main` theo đúng commit SHA đã được phê duyệt.

---

# 1. Mục tiêu nâng cấp

Nâng cấp `agent-team-standard` từ bộ khung quy trình và cấu hình khởi đầu thành một **Enterprise Agent Development Framework** có khả năng được áp dụng lặp lại cho nhiều repository và dự án khác nhau.

Framework sau nâng cấp phải giúp một đội ngũ Agent có thể:

1. Tiếp nhận yêu cầu và biến yêu cầu thành kế hoạch có cấu trúc.
2. Phân rã công việc thành các task đủ nhỏ, có chủ sở hữu, phụ thuộc và tiêu chí nghiệm thu rõ ràng.
3. Làm việc song song mà không gây xung đột code, contract hoặc tài nguyên.
4. Thực thi liên tục 24/7, có hàng đợi, giới hạn tài nguyên, retry và phục hồi sau lỗi.
5. Quản lý context và bàn giao giữa Agent/Session mà không phụ thuộc vào lịch sử hội thoại.
6. Review độc lập, kiểm thử bằng công cụ thực tế và chỉ công nhận hoàn thành khi có bằng chứng.
7. Tích hợp thay đổi an toàn, kiểm soát regression và bảo vệ nhánh chính.
8. Theo dõi toàn bộ hoạt động, chi phí, thời gian, lỗi và lịch sử quyết định.
9. Có thể thay đổi model, runtime hoặc công cụ thực thi mà không phải thiết kế lại toàn bộ framework.
10. Khởi tạo nhanh một dự án mới nhưng không áp đặt nghiệp vụ, stack hoặc kiến trúc ứng dụng cụ thể lên dự án đó.
11. Cho phép tùy biến và mở rộng thành phần của từng dự án thông qua cấu hình/profile/adapter/extension có contract, không phải sửa hoặc fork core cho mỗi dự án.
12. Cho phép thay đổi thành phần Agent Team theo từng task và từng dự án; không cố định số lượng Worker, danh sách role, model hoặc runtime.

**Kết quả mong muốn:** Người vận hành cung cấp mô tả và tài liệu của dự án cụ thể; Project Discovery/Bootstrap tạo Project Profile, yêu cầu, kiến trúc, role needs, routing, quyền, workflow và test strategy tương ứng. Framework cung cấp quy chuẩn chung; Project Profile cung cấp phần riêng của dự án. Agent Team được tổ chức động để thực hiện theo các cổng kiểm soát đã định nghĩa, với con người giữ quyền quyết định đối với những hành động có rủi ro cao.

**Ranh giới quan trọng:** Framework không tự biết sản phẩm cần xây là gì. Framework chỉ cung cấp cách một đội Agent tiếp nhận yêu cầu, lập kế hoạch, điều phối, thực thi, review, test, tích hợp và bàn giao. Nội dung sản phẩm chỉ xuất hiện sau khi một dự án cụ thể được khởi tạo.

# 2. Nguyên tắc thiết kế bắt buộc

## 2.1. Tách biệt Governance, Orchestration và Execution

Framework phải phân định rõ ba lớp:

- **Governance:** Quy định cách làm việc, vai trò, policy, tiêu chuẩn chất lượng, quy trình, contract và điều kiện nghiệm thu.
- **Orchestration:** Quản lý task, dependency, ownership, dispatch, worker lifecycle, trạng thái, retry, checkpoint và lịch chạy.
- **Execution:** Runtime thực thi nhiệm vụ, ví dụ Claude Code, OpenCode hoặc runtime khác.

Trong operating profile mặc định, phải phân biệt hai loại thẩm quyền:

- **Leader — Planning/Command Authority:** nhận yêu cầu từ chủ dự án; phân tích, làm rõ, thiết kế/đề xuất kiến trúc, lập kế hoạch, chia task, xác định dependency, acceptance criteria, ưu tiên và giới hạn thực thi. Leader gửi kế hoạch/lệnh điều phối đã xác định cho Orca. Leader là nơi quyết định thay đổi phạm vi, mục tiêu, kiến trúc hoặc kế hoạch cấp cao.
- **Orca — Execution Orchestration Authority:** tiếp nhận chỉ đạo/kế hoạch từ Leader; xác thực điều kiện thực thi theo policy; tổ chức và dispatch Worker; quản lý task state, dependency execution, session, worktree, concurrency, retry, checkpoint, handoff và thu thập kết quả. Orca được quyền tối ưu thứ tự dispatch/lựa chọn worker trong giới hạn kế hoạch, capability và policy đã duyệt, nhưng không tự thay đổi mục tiêu sản phẩm, scope, kiến trúc hoặc acceptance criteria đã được Leader/chủ dự án duyệt.

Luồng mặc định là **Chủ dự án → Claude Code Leader → Orca → Agent Team/Workers → Review/QA → Orca cập nhật trạng thái và điều phối tích hợp → Leader giám sát các decision gate/escalation**. Leader không bypass Orca để tự tạo/dispatch/quản lý Worker hoặc Worktree. Orca không thay Leader quyết định sản phẩm và kiến trúc.

Không được coi prompt hoặc file hướng dẫn là một hệ thống điều phối tự động. Không được coi Orca là nơi chứa toàn bộ quy tắc nghiệp vụ/kỹ thuật của mọi dự án. Không được để logic điều phối bị khóa cứng vào một model hoặc một nhà cung cấp.

## 2.2. Một nguồn sự thật cho từng loại dữ liệu

Phải xác định rõ hệ thống nào là nguồn dữ liệu chuẩn (source of truth) cho từng nhóm:

- Source code, commit, branch và merge history: Git.
- Task, dependency, ownership, dispatch và trạng thái orchestration: một state store chính đã được cấu hình.
- Worker, Session và Worktree runtime: Orca hoặc adapter/runtime tương ứng.
- Quy tắc chung của framework: Agent Team Standard.
- Quy tắc riêng của repository: tài liệu và cấu hình thuộc repository đó.
- Kết quả kiểm thử: QA runner/CI và evidence được lưu có liên kết tới commit.
- Quyết định kiến trúc: ADR/decision records trong repository.
- Secret: secret manager hoặc biến môi trường an toàn, tuyệt đối không lưu trong repository.

Không duy trì nhiều bản trạng thái độc lập có thể mâu thuẫn. Nếu cần cache hoặc đồng bộ, phải có quy tắc ownership, version, reconciliation và xử lý conflict.

## 2.3. State ngoài context

Không dùng hội thoại làm nơi lưu trạng thái duy nhất. Mọi thông tin cần để tiếp tục công việc phải được lưu thành dữ liệu có cấu trúc: task, acceptance criteria, dependency, checkpoint, handoff, decision, QA evidence và trạng thái worker.

## 2.4. Bounded autonomy

Tự động hóa phải nằm trong giới hạn rõ ràng: số worker, số lần retry, thời gian chạy, chi phí, quyền file, quyền lệnh, quyền truy cập môi trường và các hành động cần phê duyệt.

## 2.5. Framework dùng chung, không cố định một dự án

Core framework chỉ chứa năng lực và quy trình tổng quát để nhiều Agent Team có thể dùng lặp lại cho nhiều dự án. Framework không phải template đã đóng khung một sản phẩm hoặc một ngành nghề. Không hardcode tên module, domain, bảng dữ liệu, API, UX/UI, quy tắc ngành nghề, business workflow, stack, package manager hoặc kiến trúc ứng dụng của một dự án cụ thể vào phần dùng chung.

Một framework installation phải có khả năng phục vụ các dự án khác nhau, kể cả dự án mới hoàn toàn hoặc repository hiện hữu. Các yêu cầu, kiến trúc, stack, cấu trúc repository, role needs, runtime/model routing, quyền, integrations, CI/CD và test strategy của từng dự án được khai báo riêng ở Project Profile/Project Layer.

Không được nhầm **framework operating workflow** với **business/product workflow**. Framework chuẩn hóa cách đội Agent làm việc; dự án cụ thể mới định nghĩa sản phẩm, nghiệp vụ, domain và luồng người dùng cần xây dựng.

## 2.6. Project Profile và cơ chế tùy biến

Mỗi dự án được khởi tạo từ framework phải có lớp cấu hình riêng (Project Profile hoặc cấu trúc tương đương), tối thiểu mô tả những nội dung cần thiết cho dự án đó: project scope, repository mode, application/module map, stack, coding conventions, domain documentation, contracts, role/capability needs, runtime/model routing, permission boundaries, QA/test strategy, integration target và deployment metadata khi có. Không bắt buộc mọi dự án phải khai báo mọi trường nếu không áp dụng.

Project Profile có thể mở rộng qua config, schema extension, adapter, plugin/hook hoặc project-owned documentation theo contract. Việc tùy biến phải có versioning, validation, ownership và compatibility checks. Không sửa core chỉ để đáp ứng một yêu cầu riêng của dự án nếu có thể giải quyết bằng project configuration hoặc extension. Không cho phép project override âm thầm vô hiệu hóa các safety policy và governance gate bắt buộc của framework.

## 2.7. Dynamic Agent Team Composition

Không cố định số lượng Agent, tên role, số Worker hoặc model/runtime cho mọi dự án. Leader xác định nhu cầu role và capability theo yêu cầu, độ phức tạp, dependency, rủi ro và ngân sách của từng dự án/milestone/task. Orca điều phối số Worker thực tế trong giới hạn concurrency, quota, resource và policy. Role mới hoặc project-specific role chỉ được bổ sung ở project layer hoặc qua extension có contract; không làm phình core cho một use case đơn lẻ.

# 3. Kiến trúc tổng thể cần đạt

Framework cần mô hình hóa các lớp sau:

1. **Reusable Core/Governance Layer:** Các contract, workflow, policy và quality gate dùng chung.
2. **Project Profile/Extension Layer:** Cấu hình và extension riêng của từng dự án, không trộn vào core.
3. **Project Bootstrap Layer:** Khởi tạo framework vào repository mới hoặc repository hiện hữu.
4. **Orchestration Layer:** Task lifecycle, dependency graph, dispatch, worker pool, scheduler, retry, checkpoint và recovery.
5. **Runtime Adapter Layer:** Tích hợp Orca, Claude Code, OpenCode và runtime tương lai qua adapter.
6. **Context & Knowledge Layer:** Project index, module map, context package, checkpoint, handoff và tài liệu có phiên bản.
7. **Quality & Verification Layer:** Review, lint, typecheck, test, build, security scan và acceptance.
8. **Observability Layer:** Logs, metrics, traces, audit events, dashboard và báo cáo.
9. **Safety & Approval Layer:** Quyền hạn, sandbox, secret handling, approval gates và rollback.
10. **Continuous Operations Layer:** Scheduler, queue recovery, health check, worker replacement và vận hành liên tục khi có hạ tầng tương ứng.

Các lớp phải có ranh giới và giao diện rõ ràng. Một thay đổi runtime không được buộc phải sửa toàn bộ governance hoặc project documentation.

# 4. Yêu cầu nâng cấp cấu trúc repository

Giữ tương thích với cấu trúc hiện tại, nhưng tổ chức lại và bổ sung theo hướng dễ bảo trì. Đây là cấu trúc định hướng; không bắt buộc tạo mọi file nếu tính năng tương ứng chưa được triển khai.

```text
project-root/
├── AGENTS.md
├── CLAUDE.md
├── README.md
│
├── .agent-team/
│   ├── config/
│   │   ├── framework.json
│   │   ├── team.json
│   │   ├── routing.json
│   │   ├── orchestration.json
│   │   ├── concurrency.json
│   │   ├── context-policy.json
│   │   ├── retry-policy.json
│   │   ├── quality-gates.json
│   │   ├── permissions.json
│   │   └── observability.json
│   ├── schemas/
│   │   ├── project.schema.json
│   │   ├── task.schema.json
│   │   ├── worker.schema.json
│   │   ├── dispatch.schema.json
│   │   ├── checkpoint.schema.json
│   │   ├── handoff.schema.json
│   │   ├── decision.schema.json
│   │   ├── review.schema.json
│   │   ├── qa-evidence.schema.json
│   │   └── event.schema.json
│   ├── prompts/
│   ├── workflows/
│   ├── policies/
│   ├── templates/
│   ├── adapters/
│   │   ├── orca/
│   │   ├── claude-code/
│   │   └── opencode/
│   ├── storage/
│   │   ├── migrations/
│   │   └── seeds/
│   ├── state/
│   │   └── README.md
│   ├── reports/
│   └── generated/
│
├── .claude/
│   └── agents/
├── .opencode/
│   └── agents/
│
├── docs/
│   ├── project/
│   ├── architecture/
│   ├── decisions/
│   ├── contracts/
│   ├── modules/
│   ├── engineering/
│   ├── operations/
│   └── onboarding/
│
├── scripts/
│   ├── agent_team.py
│   └── ...
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── contract/
│   ├── fixtures/
│   └── ...
│
└── .github/ hoặc CI configuration tương ứng
```

## 4.1. Quy tắc cấu trúc

- `AGENTS.md` phải ngắn, là entry point và chỉ dẫn Agent đọc đúng tài liệu cần thiết.
- `CLAUDE.md` không được sao chép toàn bộ policy; chỉ dẫn Claude Code tuân theo entry point và vai trò Leader.
- Prompt chỉ mô tả trách nhiệm, cách thực hiện và output của role; policy quan trọng phải nằm trong policy/workflow có thể kiểm tra.
- `config/` chứa cấu hình máy đọc được; không dùng JSON làm nơi chứa tài liệu dài.
- `schemas/` phải xác thực dữ liệu đầu vào/đầu ra của các thành phần tự động.
- `workflows/` mô tả state transition, điều kiện vào/ra, nhánh lỗi và người có quyền quyết định.
- `policies/` mô tả nguyên tắc bắt buộc và mức độ thực thi.
- `templates/` cung cấp biểu mẫu chuẩn cho task, bug, handoff, checkpoint, review, QA và ADR.
- `adapters/` chứa tích hợp theo từng runtime; không để lệnh riêng của Orca/OpenCode/Claude rải rác trong core.
- `storage/` chứa schema và migration cho state store nếu framework sử dụng state store riêng.
- `state/` không được trở thành bản sao tùy tiện của trạng thái Orca hoặc state store chính.
- `docs/` là tài liệu dự án; không đưa toàn bộ tài liệu dự án vào context mặc định của mọi Agent.
- Thư mục được sinh tự động phải phân biệt với file do người dùng quản lý; bootstrap/update không được ghi đè nội dung tùy chỉnh.

# 5. Yêu cầu về Project Bootstrap và Framework Lifecycle

Phải phát triển quy trình bootstrap có thể chạy lặp lại, an toàn và có kiểm tra.

## 5.1. Khởi tạo dự án mới

Bootstrap phải:

1. Kiểm tra repository, Git state và cấu trúc hiện có.
2. Nhận diện repository mới hay đã tồn tại.
3. Phát hiện các file hướng dẫn/cấu hình hiện hữu như `AGENTS.md`, `CLAUDE.md`, `.claude/`, `.opencode/`.
4. Không ghi đè mù quáng; hỗ trợ merge, backup hoặc yêu cầu xác nhận khi có conflict.
5. Tạo bộ khung core.
6. Tạo vùng project-specific trống hoặc template, không tự bịa nghiệp vụ.
7. Tạo project manifest và framework version.
8. Chạy validation sau bootstrap.
9. Tạo báo cáo các bước đã thực hiện, phần cần người dùng cung cấp và phần chưa được cấu hình.

## 5.2. Cập nhật framework

Phải có cơ chế upgrade từ phiên bản framework cũ:

- Có version và migration note.
- Phân biệt file framework-managed với project-managed.
- Tạo diff trước khi áp dụng.
- Không xóa hoặc ghi đè tùy chỉnh của dự án.
- Có backup hoặc rollback.
- Kiểm tra tương thích schema/config.
- Báo cáo thay đổi breaking và yêu cầu xử lý thủ công nếu có.

## 5.3. Kiểm tra tính sẵn sàng

Cung cấp lệnh hoặc workflow kiểm tra:

- Cấu trúc framework.
- Schema và config.
- Runtime/CLI được cấu hình.
- Adapter tương thích.
- Git và Worktree.
- State store/queue nếu sử dụng.
- Test runner và CI.
- Secret/configuration readiness.
- Quyền truy cập và approval settings.

Kết quả phải phân loại `READY`, `WARNING`, `BLOCKED`; không tuyên bố sẵn sàng nếu chưa kiểm tra được.

# 6. Yêu cầu về Project Discovery và Planning

Framework phải quy định quy trình khám phá dự án trước khi triển khai code.

## 6.1. Project Discovery

Leader phải tạo một hồ sơ dự án có cấu trúc, tối thiểu gồm:

- Mục tiêu và phạm vi ở mức do người vận hành cung cấp.
- Các yêu cầu đã biết, chưa rõ và giả định.
- Ràng buộc kỹ thuật đã được xác nhận.
- Hệ thống hiện hữu và điểm tích hợp.
- Mức độ rủi ro và vùng chưa chắc chắn.
- Câu hỏi cần người phụ trách quyết định.
- Danh sách tài liệu đầu vào và nguồn tham chiếu.

Không được tự biến giả định thành yêu cầu đã duyệt.

## 6.2. Planning Hierarchy

Chuẩn hóa phân cấp:

`Project → Milestone → Epic/Workstream → Task → Subtask`

Không phải mọi dự án đều cần đủ mọi tầng, nhưng task phải có cấu trúc đủ để điều phối.

## 6.3. Task Definition of Ready

Task chỉ được dispatch khi có tối thiểu:

- ID duy nhất.
- Mục tiêu và phạm vi.
- Owner/role chịu trách nhiệm.
- Acceptance criteria có thể kiểm chứng.
- Dependencies.
- Tài liệu/context tham chiếu.
- File/module scope hoặc vùng ảnh hưởng dự kiến.
- Quyền và môi trường cần thiết.
- Cách kiểm thử.
- Điều kiện dừng và escalation.

Nếu thiếu thông tin thiết yếu, task phải ở trạng thái `BLOCKED` hoặc `NEEDS_CLARIFICATION`, không được tự suy diễn.

## 6.4. Dependency Graph

- Biểu diễn dependency rõ ràng.
- Phát hiện vòng lặp dependency.
- Không dispatch task khi prerequisite chưa đạt.
- Cho phép task độc lập chạy song song.
- Có cơ chế cập nhật kế hoạch khi dependency thay đổi.
- Ghi lại lý do khi Leader thay đổi thứ tự hoặc phạm vi.

# 7. Yêu cầu về Task Lifecycle và Orchestration

Chuẩn hóa state machine cho task. Tên trạng thái có thể điều chỉnh nhưng phải có ý nghĩa và chuyển trạng thái hợp lệ.

Trạng thái tham khảo:

`DRAFT → READY → QUEUED → DISPATCHED → IN_PROGRESS → REVIEW → QA → ACCEPTED → INTEGRATED → DONE`

Nhánh ngoại lệ:

`BLOCKED`, `NEEDS_CLARIFICATION`, `FAILED`, `RETRY_PENDING`, `REJECTED`, `CANCELLED`, `REOPENED`.

Mỗi chuyển trạng thái phải ghi:

- Actor/Agent hoặc hệ thống thực hiện.
- Thời điểm.
- Trạng thái trước và sau.
- Lý do.
- Evidence hoặc artifact liên quan.
- Correlation ID/trace ID.
- Có yêu cầu approval hay không.

## 7.1. Ownership

- Mỗi task có đúng một owner chịu trách nhiệm chính tại một thời điểm.
- Reviewer, QA và helper là các vai trò hỗ trợ, không được làm mờ ownership.
- Chuyển owner phải có handoff và event ghi nhận.
- Không cho phép hai Worker cùng sở hữu quyền ghi lên cùng phạm vi task nếu không có cơ chế phối hợp được phê duyệt.

## 7.2. Dispatch

Dispatcher phải:

- Chọn runtime/model theo capability và policy, không hardcode model vào workflow.
- Kiểm tra worker availability, concurrency, quota và quyền.
- Gửi context package tối thiểu cần thiết.
- Gắn timeout, retry policy và cancellation token.
- Lưu dispatch request/response và runtime identifier.
- Xử lý trường hợp runtime không khởi chạy, mất kết nối hoặc trả kết quả không hợp lệ.

## 7.3. Queue và ưu tiên

Cần hỗ trợ:

- Hàng đợi bền vững.
- Priority và fairness.
- Giới hạn theo project, role, runtime và model provider.
- Backpressure khi hệ thống quá tải.
- Chống starvation cho task ưu tiên thấp.
- Idempotency để tránh thực thi trùng khi retry.
- Dead-letter queue cho task lỗi nhiều lần.
- Pause/resume/cancel có kiểm soát.

Không mặc định tăng số Worker sẽ tăng throughput. Concurrency phải được quyết định dựa trên mức độ độc lập của task, tài nguyên, rate limit, chi phí và xung đột.

# 8. Yêu cầu về Agent Role và Runtime Adapter

## 8.1. Role contract

Mỗi role cần khai báo:

- Mục tiêu.
- Trách nhiệm.
- Việc được phép làm.
- Việc không được phép làm.
- Input bắt buộc.
- Output schema.
- Tool permissions.
- Context cần đọc.
- Điều kiện hoàn thành.
- Điều kiện cần escalation.
- Runtime capability yêu cầu.

Role phải độc lập với model cụ thể. Model có thể được thay đổi thông qua routing config.

## 8.2. Runtime Adapter

Tách tích hợp Orca, Claude Code và OpenCode khỏi core workflow.

Mỗi adapter phải cung cấp giao diện thống nhất tương đương:

- `capabilities`
- `health_check`
- `start_session`
- `dispatch_task`
- `get_status`
- `collect_result`
- `cancel`
- `resume_or_recover`
- `collect_usage`
- `close_session`

Tên hàm thực tế có thể khác theo ngôn ngữ triển khai; điều bắt buộc là contract thống nhất và có test adapter.

Adapter phải kiểm tra phiên bản CLI/API và capability thực tế. Không giả định mọi phiên bản Orca đều có cùng tính năng. Không phụ thuộc vào một tính năng Experimental mà không có fallback hoặc cảnh báo rõ ràng.

## 8.3. Capability-based routing

Routing dựa trên năng lực cần thiết của task, ví dụ coding, planning, review, file analysis hoặc test execution; không chỉ dựa trên tên Agent.

Nếu runtime không hỗ trợ capability yêu cầu, task phải được route sang runtime phù hợp hoặc chuyển `BLOCKED`, không âm thầm bỏ qua yêu cầu.

# 9. Yêu cầu về Context Engineering, Memory và Handoff

Đây là một trong những hạng mục ưu tiên cao nhất.

## 9.1. Context Package

Mỗi task được cấp một context package có cấu trúc, gồm:

- Mục tiêu task.
- Acceptance criteria.
- Phạm vi và giới hạn.
- Tài liệu liên quan.
- Module/contract liên quan.
- Các quyết định đã duyệt.
- Trạng thái code/branch/commit.
- Dependencies và kết quả prerequisite.
- Test command và kết quả gần nhất.
- Các rủi ro, giả định và câu hỏi chưa giải quyết.

Không tự động nạp toàn bộ repository hoặc toàn bộ lịch sử chat vào mọi Worker.

## 9.2. Context Layering

Tổ chức context theo tầng:

1. Global framework rules.
2. Project-level instructions.
3. Module-level documentation.
4. Task-specific context.
5. Current execution state.
6. Tool/runtime instructions.

Agent chỉ đọc tầng cần thiết và phải biết nguồn, phiên bản, thời điểm cập nhật của tài liệu quan trọng.

## 9.3. Project Index và Module Manifest

Cần có index giúp Agent tìm đúng tài liệu, code ownership, dependency và test command mà không phải quét toàn repository mỗi lần.

Index phải được cập nhật có kiểm soát khi cấu trúc hoặc module thay đổi. Có thể dùng manifest máy đọc được kết hợp tài liệu Markdown.

## 9.4. Checkpoint

Checkpoint phải ghi được:

- Task và Worker.
- Branch/worktree/commit hiện tại.
- Mục tiêu và trạng thái.
- Những gì đã hoàn thành.
- Những gì chưa hoàn thành.
- File đã thay đổi.
- Lệnh đang chạy hoặc thao tác chưa an toàn.
- Kết quả kiểm thử.
- Lỗi và giả định.
- Bước tiếp theo cụ thể.
- Các thông tin cần xác minh lại.

Checkpoint không được khẳng định trạng thái code nếu chưa đối chiếu Git/runtime thực tế.

## 9.5. Handoff và Recovery

Agent tiếp quản phải:

1. Đọc checkpoint/handoff.
2. Kiểm tra trạng thái Git và Worktree.
3. Kiểm tra task state và dependency.
4. Xác minh artifact và test evidence.
5. Phát hiện dữ liệu cũ hoặc mâu thuẫn.
6. Chỉ tiếp tục sau khi xác minh.

Không coi nội dung handoff là sự thật tuyệt đối nếu repository state khác với mô tả.

## 9.6. Context Rotation

- Theo dõi token/context usage nếu runtime cung cấp dữ liệu đáng tin cậy.
- Nếu không có telemetry, dùng checkpoint theo bước hoặc ngưỡng vận hành thận trọng; không giả lập phần trăm chính xác.
- Không rotate giữa thao tác ghi file, migration hoặc lệnh không thể khôi phục.
- Có cơ chế dừng nhận task mới, checkpoint, đóng session và tiếp quản an toàn.
- Không làm mất log, artifact hoặc thông tin lỗi khi rotate.

# 10. Yêu cầu về Git, Worktree và tích hợp song song

- Mỗi task có vùng làm việc cách ly mặc định.
- Quy định branch naming và commit convention ở mức framework có thể cấu hình.
- Khai báo file/module ownership và vùng có nguy cơ xung đột.
- Có kiểm tra dirty state trước khi tạo, reset hoặc xóa Worktree.
- Không tự xóa Worktree chứa thay đổi chưa được bảo toàn.
- Có quy trình rebase/merge/integration riêng.
- Kiểm tra conflict trước khi tích hợp.
- Không để nhiều Worker cùng sửa một contract hoặc shared file mà không có owner.
- Có cơ chế lock/reservation khi cần bảo vệ tài nguyên dùng chung.
- Lưu mapping task ↔ branch ↔ worktree ↔ commit ↔ review ↔ QA evidence.
- Mọi thao tác reset, force push, branch deletion hoặc rewrite history phải bị giới hạn quyền và có approval phù hợp.

# 11. Yêu cầu về Review, QA và Quality Gates

## 11.1. Independent Review

Reviewer phải độc lập với Coder của phần thay đổi được review.

Mặc định Reviewer chỉ đọc. Nếu cần sửa, phải chuyển thành task remediation riêng hoặc cấp quyền riêng có kiểm soát.

Review phải kiểm tra tối thiểu:

- Mức độ đáp ứng yêu cầu.
- Logic và edge cases.
- Tương thích API/data contract.
- Bảo mật và quyền truy cập.
- Hiệu năng và khả năng mở rộng khi liên quan.
- Khả năng bảo trì.
- Regression risk.
- Test coverage và chất lượng test.
- Tác động tới module phụ thuộc.

Finding phải có severity, vị trí, bằng chứng, tác động và đề xuất xử lý. Không tạo finding chung chung không thể xác minh.

## 11.2. Automated QA

Framework phải hỗ trợ các gate có thể cấu hình:

- Formatting/lint.
- Static analysis.
- Type checking.
- Unit tests.
- Integration tests.
- Contract tests.
- End-to-end tests.
- Build/package.
- Security/dependency scans.
- Migration validation.
- Performance checks khi phù hợp.

Không ép mọi dự án phải có cùng bộ công cụ. Project bootstrap phải yêu cầu dự án khai báo test strategy và lệnh kiểm thử thực tế.

## 11.3. QA Evidence

Mỗi kết quả QA phải lưu:

- Commit SHA.
- Environment/runtime version.
- Command hoặc test suite.
- Thời điểm.
- Exit code.
- Pass/fail/skip.
- Log hoặc artifact tham chiếu.
- Lý do skip và người phê duyệt nếu có.

Không được đánh dấu task `ACCEPTED` chỉ dựa trên lời khẳng định của Coder hoặc Reviewer.

## 11.4. Bounded Fix Loop

- Có giới hạn vòng review/fix theo config.
- Mỗi vòng phải liên kết finding với remediation.
- Sau mỗi lần sửa phải chạy lại test liên quan.
- Khi vượt giới hạn hoặc lỗi lặp lại, chuyển Leader phân tích nguyên nhân và escalation.
- Không tự động sửa lan sang phạm vi không thuộc task.
- Không che lỗi bằng cách xóa test, hạ tiêu chuẩn hoặc bỏ qua gate mà không có approval.

## 11.5. Integration Gate

Chỉ tích hợp khi:

- Task đủ điều kiện nghiệm thu.
- Review đã đạt.
- QA bắt buộc đã đạt.
- Không có conflict chưa xử lý.
- Contract/dependency tương thích.
- Commit và evidence được liên kết.
- Không có approval đang chờ.

# 12. Yêu cầu vận hành liên tục 24/7 và khả năng phục hồi

Framework phải được thiết kế cho hệ thống chạy lâu dài, không chỉ một phiên làm việc tương tác.

## 12.1. Worker Lifecycle

Chuẩn hóa các trạng thái worker: `STARTING`, `IDLE`, `BUSY`, `WAITING`, `UNHEALTHY`, `STOPPING`, `STOPPED`, `LOST`.

Cần có:

- Health check/heartbeat.
- Timeout và lease cho task đang giữ.
- Phát hiện worker mất kết nối.
- Hủy hoặc thu hồi task theo chính sách.
- Worker replacement.
- Resume/recovery từ checkpoint.
- Graceful shutdown.
- Không cấp cùng một task cho hai worker có quyền ghi đồng thời nếu chưa có idempotency/lease fencing phù hợp.

## 12.2. Scheduler

- Hỗ trợ task queue liên tục và lịch chạy.
- Có timezone rõ ràng.
- Có retry/backoff.
- Có xử lý missed schedule.
- Có chống chạy trùng.
- Có pause/resume theo project hoặc toàn hệ thống.
- Có maintenance window nếu cần.
- Có lịch bảo trì và kiểm tra health.

## 12.3. Failure Handling

Phải định nghĩa cách xử lý:

- Model/API provider timeout hoặc rate limit.
- Hết quota hoặc ngân sách.
- Runtime/CLI crash.
- Worker bị kill.
- Orca hoặc adapter mất kết nối.
- State store/queue tạm thời không truy cập được.
- Git conflict.
- Test runner treo.
- Context hết hoặc session mất.
- Kết quả Agent sai schema hoặc không có evidence.

Mọi lỗi phải có phân loại, retry policy, escalation và audit event. Retry chỉ áp dụng tự động cho lỗi có thể retry an toàn.

## 12.4. Idempotency và Exactly-once Effects

Không giả định hệ thống phân tán có thể bảo đảm mọi tác vụ chỉ chạy đúng một lần. Thiết kế theo hướng at-least-once delivery kết hợp idempotency key, deduplication và lease/locking cho các thao tác có side effect.

## 12.5. Backup và Disaster Recovery

- Backup state store theo lịch.
- Kiểm tra khả năng restore.
- Bảo toàn task state, audit log và QA evidence.
- Có hướng dẫn phục hồi sau mất máy/runtime.
- Có quy trình khôi phục queue và worker.
- Xác định RPO/RTO ở cấp triển khai; không hardcode một giá trị chung cho mọi dự án.

# 13. Yêu cầu bảo mật và quyền hạn

- Least privilege cho từng role/runtime.
- Phân biệt quyền đọc, ghi, chạy lệnh, truy cập mạng, truy cập secret và deploy.
- Không đưa secret vào prompt, log, checkpoint, issue hoặc Git.
- Có secret redaction ở log và artifact.
- Dùng sandbox/container hoặc môi trường cách ly phù hợp.
- Giới hạn quyền shell và command nguy hiểm.
- Không cho Agent tự thay đổi quyền của chính nó.
- Có approval gate cho thao tác phá hủy dữ liệu, production deployment, destructive migration, thay đổi secret, quyền truy cập và thao tác có tác động lớn.
- Bảo vệ khỏi prompt injection trong tài liệu, issue, website, log và dữ liệu bên ngoài.
- Phân biệt nội dung dữ liệu không đáng tin cậy với instruction của framework.
- Có audit trail cho hành động nhạy cảm.
- Có chính sách retention và xóa dữ liệu phù hợp.

# 14. Yêu cầu Observability và Dashboard

Framework cần có khả năng quan sát từ cấp Project đến từng Task/Worker.

## 14.1. Logs, Metrics, Traces

Theo dõi tối thiểu:

- Project/task/worker/session/dispatch IDs.
- Task state transition.
- Worker heartbeat và thời gian chạy.
- Queue depth và thời gian chờ.
- Success/failure/retry rate.
- Thời gian thực hiện theo loại task/role/runtime.
- Model/provider usage và chi phí nếu lấy được dữ liệu.
- Token/context usage nếu runtime cung cấp.
- QA pass/fail và thời gian kiểm thử.
- Review finding và vòng remediation.
- Runtime/adapter errors.
- Approval pending và blocked tasks.

## 14.2. Correlation

Một task phải có thể truy vết xuyên suốt: yêu cầu → plan → dispatch → session → branch/worktree → commit → review → QA → integration.

## 14.3. Báo cáo

Cần có báo cáo theo project, milestone, role, worker và khoảng thời gian. Phải phân biệt số liệu thực tế, ước tính và dữ liệu không thu thập được.

Dashboard không được chỉ hiển thị “Agent đang chạy”; phải cho biết Agent đang làm task nào, trạng thái, thời gian, blocker, artifact và hành động tiếp theo.

# 15. Yêu cầu quản lý chi phí và tài nguyên

- Giới hạn concurrency tổng và theo project/runtime/provider.
- Có quota/token/cost budget nếu provider hỗ trợ.
- Có timeout cho task/session.
- Có chính sách dừng task runaway.
- Ưu tiên model theo capability, độ khó, rủi ro và ngân sách.
- Không dùng model mạnh cho mọi task nếu task có thể được xử lý bởi model phù hợp hơn.
- Không tự động hạ model cho task quan trọng nếu chưa có policy.
- Có cơ chế backpressure khi CPU/RAM/GPU/disk/API quota vượt ngưỡng.
- Lưu chi phí theo project/task/role nếu dữ liệu có sẵn.
- Có cảnh báo khi vượt ngưỡng và cơ chế pause có kiểm soát.

# 16. Yêu cầu tài liệu dự án và Knowledge Management

Framework không định nghĩa nghiệp vụ thay dự án, nhưng phải yêu cầu mỗi dự án có cách lưu và tra cứu tài liệu nhất quán.

Các nhóm tài liệu nên hỗ trợ:

- Project overview và scope.
- Requirements và acceptance criteria.
- Architecture overview.
- Architecture decision records.
- Module map và ownership.
- API/data/event contracts.
- Engineering conventions.
- Test strategy.
- Deployment/operations runbook.
- Risk/assumption/open questions.
- Change history.

Yêu cầu:

- Tài liệu có owner, trạng thái, version hoặc lịch sử thay đổi.
- Tách nội dung draft, proposed, approved và deprecated.
- Agent phải trích dẫn đường dẫn/tên tài liệu nguồn khi đưa ra quyết định.
- Tài liệu mâu thuẫn phải được phát hiện và đưa vào trạng thái cần giải quyết.
- Không tự động sửa tài liệu chuẩn đã duyệt mà không có workflow cập nhật.
- Không nhân bản một nội dung chuẩn thành nhiều bản dễ lệch nhau.

# 17. Yêu cầu về CLI và Automation Interface

Nâng cấp `scripts/agent_team.py` hoặc công cụ CLI tương đương thành giao diện thao tác có kiểm tra, nhưng không biến CLI thành một orchestration engine không được kiểm soát.

CLI nên hỗ trợ các nhóm lệnh:

- `init` / `bootstrap`
- `upgrade`
- `validate`
- `doctor`
- `project inspect`
- `task create/list/show/validate`
- `workflow validate`
- `checkpoint create/verify`
- `handoff create/verify`
- `report`
- `adapter status`
- `state reconcile`
- `schema validate`

Yêu cầu CLI:

- Có `--json` cho automation.
- Exit code nhất quán.
- Có dry-run cho thao tác thay đổi.
- Có log và correlation ID.
- Không in secret.
- Kiểm tra input bằng schema.
- Không tự thực hiện hành động phá hủy nếu thiếu xác nhận.
- Có unit và integration tests.
- Tương thích ngược có tài liệu khi thay đổi command/schema.

# 18. Yêu cầu kiểm thử chính framework

Framework phải tự được kiểm thử như một sản phẩm phần mềm.

Các nhóm test tối thiểu:

1. Schema validation tests.
2. Config validation tests.
3. Bootstrap tests trên repository trống.
4. Bootstrap tests trên repository đã có file hướng dẫn.
5. Upgrade/migration tests.
6. Adapter contract tests.
7. Task state machine tests.
8. Dependency graph tests.
9. Dispatch/queue/retry tests.
10. Idempotency và duplicate execution tests.
11. Checkpoint/handoff/recovery tests.
12. Permission/policy tests.
13. QA evidence validation tests.
14. Failure injection tests.
15. Concurrency/worktree conflict tests.
16. Secret redaction tests.
17. End-to-end workflow tests.

Phải có fixture/mock runtime để test mà không cần tiêu tốn API model ở mọi lần CI. Các test tích hợp với runtime thật được phân thành nhóm riêng.

# 19. Yêu cầu tương thích và khả năng mở rộng

- Core contracts/workflows không được phụ thuộc cứng vào implementation nội bộ của Orca; tích hợp runtime phải đi qua adapter.
- **Operating profile mặc định là `ORCA_MANAGED`:** Orca là orchestrator duy nhất của Run; đây là lựa chọn vận hành mặc định, không đồng nghĩa core framework bị khóa cứng vào Orca.
- Claude Code Leader chỉ đạo Orca thực thi kế hoạch; Claude Code không tự bypass Orca để dispatch hoặc quản lý Worker/Worktree trong profile này.
- Claude Code và OpenCode được tích hợp qua adapter riêng.
- Có thể bổ sung runtime/model khác mà không thay đổi task schema cốt lõi nếu capability tương thích và adapter có conformance tests.
- Operating profile khác chỉ được kích hoạt khi có adapter, conformance tests, migration/approval và đúng một authoritative orchestrator cho mỗi Run.
- Model ID, endpoint và provider config không hardcode trong prompt.
- Có versioning cho schema, config, workflow và adapter.
- Có compatibility matrix và kiểm tra phiên bản.
- **Monorepo là mô hình mặc định** cho một sản phẩm gồm nhiều ứng dụng có quan hệ chặt chẽ; mỗi dự án thông thường có một Git repository tại thư mục gốc. Multi-repository chỉ là phương án mở rộng khi có nhu cầu độc lập về quyền truy cập, vòng đời hoặc phát hành.
- Không tạo abstraction quá mức khi chưa có use case; mỗi abstraction phải có contract và test.

# 20. Các hạng mục ưu tiên triển khai

## P0 — Bắt buộc trước khi dùng cho dự án lớn

1. Phân định source of truth và ownership dữ liệu.
2. Chuẩn hóa schema Task, Worker, Dispatch, Checkpoint, Handoff và QA Evidence.
3. Chuẩn hóa task lifecycle/state machine.
4. Task Definition of Ready và Definition of Done.
5. Context package và handoff/recovery.
6. Git Worktree isolation và mapping task–branch–commit.
7. Independent review và QA evidence bắt buộc.
8. Bounded retry/fix loop và escalation.
9. Permission policy và human approval gates.
10. Bootstrap/validate an toàn, không ghi đè tùy chỉnh.
11. Adapter contract và health check.
12. Audit log tối thiểu cho mọi state transition.

## P1 — Cần có để vận hành 24/7 ổn định

1. Durable queue và scheduler.
2. Worker heartbeat, lease, timeout và recovery.
3. Retry/backoff, dead-letter queue và idempotency.
4. Observability: logs, metrics, traces.
5. Cost/resource limits và backpressure.
6. State store migration/backup/restore.
7. Adapter integration tests.
8. Failure injection và recovery tests.
9. Project index/module manifest.
10. Dashboard/báo cáo vận hành.

## P2 — Mở rộng cho quy mô lớn

1. Multi-project control plane.
2. Multi-repository orchestration.
3. Capability-based runtime routing nâng cao.
4. Policy-as-code và approval workflow mở rộng.
5. Phân tích throughput, bottleneck và hiệu quả Worker.
6. Knowledge indexing/search nâng cao.
7. Dynamic worker pool theo quota và workload.
8. SLO/RPO/RTO và disaster recovery nâng cao.

Không triển khai tất cả P0/P1/P2 cùng lúc. Mỗi hạng mục phải có acceptance criteria, test và tài liệu vận hành.

# 21. Lộ trình nâng cấp đề xuất

## Phase 1 — Audit và chuẩn hóa nền tảng

- Kiểm kê toàn bộ file hiện tại.
- Xác định nội dung trùng lặp, mâu thuẫn và chưa được thực thi.
- Xác định source of truth.
- Chuẩn hóa naming, schema, config và version.
- Không thay đổi hành vi runtime trước khi có baseline test.

**Exit criteria:** Có báo cáo audit, kiến trúc đích, danh sách migration và test baseline.

## Phase 2 — Core Governance và Project Bootstrap

- Chuẩn hóa role contract.
- Chuẩn hóa workflow và policy.
- Hoàn thiện schema và template.
- Xây bootstrap/upgrade/validate.
- Tách core framework khỏi project-specific documentation.

**Exit criteria:** Có thể bootstrap an toàn vào repository trống và repository hiện hữu mà không ghi đè tùy chỉnh.

## Phase 3 — Orchestration Reliability

- Chuẩn hóa task state machine.
- Hoàn thiện adapter contract.
- Thêm queue, dispatch, concurrency, retry và cancellation.
- Thêm checkpoint, handoff và recovery.
- Xử lý worker lost và runtime failure.

**Exit criteria:** Task không mất trạng thái khi process/runtime restart; không dispatch trùng gây side effect; lỗi có thể truy vết và phục hồi theo policy.

## Phase 4 — Quality Automation

- Chuẩn hóa independent review.
- Chuẩn hóa QA evidence.
- Thêm bounded fix loop.
- Thêm integration gates.
- Liên kết task, commit, review và test evidence.

**Exit criteria:** Không thể đánh dấu hoàn thành nếu thiếu các gate bắt buộc hoặc evidence không khớp commit.

## Phase 5 — 24/7 Operations và Observability

- Health check và worker supervision.
- Scheduler và durable queue.
- Metrics, logs, traces và dashboard.
- Cost/resource controls.
- Backup/restore và disaster recovery.

**Exit criteria:** Có thể chạy thử dài hạn, phát hiện worker treo, phục hồi sau restart và báo cáo đầy đủ trạng thái.

## Phase 6 — Pilot và phát hành

- Thử trên một repository thử nghiệm.
- Bắt đầu với số Worker thấp.
- Kiểm thử task độc lập và task có dependency.
- Chạy failure injection.
- Đo throughput, defect escape, retry, chi phí và mức độ xung đột.
- Chỉ tăng concurrency sau khi có dữ liệu.
- Phát hành version, migration guide và rollback guide.

**Exit criteria:** Pilot đạt tiêu chí chất lượng, ổn định, khả năng phục hồi và chi phí đã được người vận hành phê duyệt.

# 22. Tiêu chí nghiệm thu tổng thể

Framework chỉ được xem là đạt yêu cầu khi chứng minh được:

- [ ] Có thể khởi tạo framework vào repository mới.
- [ ] Có thể áp dụng vào repository hiện hữu mà không ghi đè mù quáng.
- [ ] Có versioning và quy trình nâng cấp/rollback.
- [ ] Có ranh giới rõ giữa governance, orchestration và execution.
- [ ] Có source of truth rõ cho từng loại dữ liệu.
- [ ] Task có schema, owner, dependency và acceptance criteria.
- [ ] Dependency graph ngăn task chạy sai thứ tự.
- [ ] Worker có worktree isolation và lifecycle được quản lý.
- [ ] Context package, checkpoint và handoff đủ để Agent khác tiếp quản.
- [ ] Có retry, timeout, cancellation, idempotency và dead-letter handling.
- [ ] Có cơ chế phục hồi khi runtime/worker/state store bị gián đoạn.
- [ ] Reviewer độc lập với Coder và quyền được kiểm soát.
- [ ] QA evidence gắn với commit cụ thể.
- [ ] Có bounded fix loop và escalation.
- [ ] Không thể tự động vượt qua approval gate nhạy cảm.
- [ ] Có log/audit để truy vết toàn bộ vòng đời task.
- [ ] Có giới hạn concurrency, tài nguyên và chi phí.
- [ ] Có test cho chính framework và adapter.
- [ ] Có tài liệu vận hành, backup/restore và xử lý sự cố.
- [ ] Có thể thay runtime/model mà không phải viết lại core workflow.
- [ ] Không chứa business logic hoặc quy tắc ngành nghề cụ thể trong core framework.

# 23. Những điều tuyệt đối không được làm trong đợt nâng cấp này

1. Không xây dựng lại toàn bộ framework chỉ để đổi tên hoặc sắp xếp thư mục.
2. Không thay Orca bằng DeepSeek Harness hoặc runtime khác nếu chưa có bằng chứng về lợi ích.
3. Không hardcode một model/provider vào core.
4. Không đưa nghiệp vụ của một dự án cụ thể vào bộ khung dùng chung.
5. Không coi prompt là cơ chế bảo đảm quyền hạn; quyền phải được enforce ở runtime/tool layer.
6. Không coi Agent tự báo cáo hoàn thành là bằng chứng nghiệm thu.
7. Không cho phép retry vô hạn hoặc worker chạy không giới hạn.
8. Không để nhiều state store cùng ghi trạng thái chuẩn mà không có cơ chế đồng bộ.
9. Không tự động merge/deploy chỉ dựa trên lời khẳng định của Agent. Tự động tích hợp vào nhánh `dev` chỉ được phép khi các Quality Gate có thể kiểm chứng đều Pass, bằng chứng gắn với commit hợp lệ và thay đổi đi qua Merge Queue. Các hành động phá hủy hoặc triển khai có rủi ro cao vẫn phải tuân theo approval policy.
10. Không tăng số Worker trước khi kiểm chứng dependency, isolation, tài nguyên và chất lượng.
11. Không xóa file hiện hữu hoặc thay thế cấu hình dự án nếu chưa phân tích ảnh hưởng.
12. Không tạo thêm lớp abstraction, service hoặc database nếu chưa có trách nhiệm rõ ràng và tiêu chí kiểm thử.

# 24. Chỉ dẫn thực hiện dành cho Agent nhận tài liệu này

Tài liệu này là **Upgrade Requirements**, không phải yêu cầu viết lại toàn bộ framework ngay lập tức.

Agent thực hiện nâng cấp phải tuân theo trình tự:

1. Đọc và audit toàn bộ repository `agent-team-standard` hiện tại.
2. Lập inventory file, chức năng, quan hệ phụ thuộc và mức độ hoàn thiện.
3. Đối chiếu từng yêu cầu trong tài liệu này với hiện trạng.
4. Phân loại mỗi mục: `EXISTS`, `PARTIAL`, `MISSING`, `CONFLICT`, `NOT_APPLICABLE`.
5. Chỉ ra file cần sửa, file cần thêm, file cần giữ, file có thể loại bỏ và lý do.
6. Đề xuất migration plan theo P0/P1/P2, có dependencies và acceptance criteria.
7. Xác định các thay đổi có nguy cơ phá vỡ tương thích.
8. Trình bày kiến trúc đích và kế hoạch kiểm thử trước khi triển khai thay đổi lớn.
9. Thực hiện theo từng phase nhỏ, mỗi phase có test và review độc lập.
10. Không tự ý thêm nghiệp vụ, quy tắc sản phẩm hoặc stack cụ thể.
11. Không tự ý thay runtime/model/orchestrator hiện tại.
12. Không tuyên bố framework hỗ trợ 24/7 nếu chưa có kiểm thử restart, worker loss, queue recovery, state persistence và failure handling.
13. Bảo toàn luồng chỉ huy mặc định: Leader quyết định kế hoạch và gửi chỉ đạo cho Orca; Orca là nơi duy nhất dispatch và quản lý Agent Team trong `ORCA_MANAGED`.
14. Không biến framework thành cấu hình cố định của một sản phẩm; mọi nghiệp vụ, stack, module, kiến trúc ứng dụng và yêu cầu riêng phải nằm ở Project Profile/extension của dự án tương ứng.
15. Không cố định team size hoặc danh sách Worker; team composition phải được xác định theo nhu cầu từng task/dự án và giới hạn tài nguyên/policy.

**Nguyên tắc cuối cùng:** Framework phải làm cho quy trình xây dựng phần mềm trở nên có thể lặp lại, đo lường, kiểm soát, phục hồi và mở rộng. Mục tiêu không phải tạo ra càng nhiều Agent càng tốt, mà là tạo ra một hệ thống có thể liên tục đưa task từ yêu cầu đến sản phẩm đã được kiểm chứng với mức can thiệp thủ công hợp lý và rủi ro được kiểm soát.

---

# 25. Bổ sung kiến trúc Repository mặc định: Monorepo

## 25.1. Quyết định kiến trúc mặc định

Framework phải hỗ trợ Monorepo như mô hình mặc định cho một sản phẩm gồm nhiều ứng dụng có quan hệ chặt chẽ, ví dụ Backend, Frontend, Admin, Worker, shared packages và QA.

Nguyên tắc:

- Một dự án sản phẩm thông thường có **một Git repository tại thư mục gốc**.
- Các ứng dụng nằm trong những thư mục con của cùng repository.
- Không tạo Git repository lồng nhau trong `backend/`, `frontend/`, `admin/` hoặc các thư mục ứng dụng khác.
- Mỗi ứng dụng vẫn có thể có build, test, cấu hình môi trường, dependency và deployment service riêng.
- Thư mục dùng chung như `packages/`, `contracts/` hoặc `shared/` phải có ownership, dependency và test impact được khai báo.
- Framework không ép mọi dự án dùng cùng một package manager, workspace tool, ngôn ngữ hay framework. Bootstrap phải nhận diện hoặc yêu cầu dự án khai báo công cụ thực tế.

Multi-repository vẫn được hỗ trợ như một chế độ nâng cao khi các ứng dụng cần quyền truy cập, vòng đời, đội ngũ sở hữu hoặc nhịp phát hành độc lập. Không tự động tách Monorepo thành nhiều repository chỉ vì các ứng dụng được deploy riêng.

## 25.2. Cấu trúc tham khảo

Cấu trúc dưới đây là ví dụ định hướng, không phải cây thư mục bắt buộc cho mọi dự án:

```text
project-root/
├── .git/                       # Git duy nhất của dự án
├── backend/                    # Backend application/service
├── frontend/                   # User-facing web application
├── admin/                      # Admin application, nếu có
├── packages/                   # Shared libraries/types/contracts
├── contracts/                  # API/event/schema contracts, nếu tách riêng
├── qa/
│   ├── e2e/
│   ├── fixtures/
│   └── test-data/
├── docs/
│   ├── project/
│   ├── architecture/
│   ├── contracts/
│   ├── modules/
│   └── delivery/
├── .agent-team/
├── AGENTS.md
├── CLAUDE.md
└── README.md
```

Bootstrap phải cho phép dự án chỉ có một hoặc một số thư mục ứng dụng; không tự sinh các ứng dụng không nằm trong scope đã được duyệt.

## 25.3. Deployment độc lập trong Monorepo

Framework phải hỗ trợ mô hình một repository nhưng nhiều deployment target:

- Mỗi ứng dụng có deployment configuration, build command, start command, environment variables và health check riêng.
- Deployment service phải xác định đúng Root Directory/build context.
- Cần khai báo dependency giữa ứng dụng và shared packages.
- Thay đổi trong một ứng dụng chỉ kích hoạt pipeline/deployment liên quan nếu hệ thống CI/CD hỗ trợ path-based filtering an toàn.
- Thay đổi ở shared package, contract hoặc cấu hình dùng chung phải kích hoạt kiểm tra và build lại tất cả ứng dụng bị ảnh hưởng.
- Không được bỏ qua ảnh hưởng xuyên ứng dụng chỉ vì file thay đổi nằm ngoài thư mục ứng dụng đang deploy.
- Deployment phải ghi nhận commit SHA, application/service, environment và kết quả.

Ví dụ có thể cấu hình Backend, Frontend và Admin thành các service độc lập trên các nền tảng tương ứng. Framework chỉ quản lý metadata, dependency, trigger và evidence; không hardcode Railway, Vercel hoặc nhà cung cấp cụ thể vào core.

## 25.4. Repository manifest và change impact

Cần bổ sung một manifest máy đọc được để mô tả:

- Repository mode: `MONOREPO` hoặc `MULTI_REPO`.
- Danh sách application/service và thư mục gốc tương ứng.
- Package/module dùng chung.
- Dependency giữa các application/package.
- Build, lint, typecheck, test và deployment target theo application.
- File/path ownership.
- Quy tắc xác định ứng dụng bị ảnh hưởng khi có thay đổi.
- Các lệnh kiểm tra cấp repository và cấp application.

Manifest là cấu hình dự án; không được hardcode danh sách `backend`, `frontend`, `admin` vào core framework.

---

# 26. Bổ sung Git Branch, Worktree và quyền điều phối của Orca

## 26.1. Vai trò của nhánh `dev`

Đối với workflow mặc định được yêu cầu, `dev` là **nhánh tích hợp chung và là nhánh tập hợp cuối cùng để Review/QA toàn dự án**.

Quy tắc:

- Tất cả task/feature work branch được tích hợp về `dev` thông qua Integration/Merge Queue.
- `dev` phản ánh trạng thái code đã được tích hợp, không phải nơi Worker làm việc trực tiếp.
- `dev` là nguồn chuẩn để chạy kiểm tra tích hợp toàn dự án và cung cấp môi trường review/staging.
- Không cho Worker push trực tiếp hoặc sửa code trực tiếp trên `dev`.
- Chỉ Integration/Merge component có quyền tích hợp thay đổi sau khi các gate bắt buộc Pass.
- Mọi commit được đưa vào `dev` phải truy vết được về task, owner, branch/worktree, review và QA evidence.

Không được xem việc code đã có trên một work branch là đã được tích hợp hoặc đã hoàn thành đối với toàn dự án.

## 26.2. Worktree và branch là hai khái niệm khác nhau

Framework phải mô hình hóa riêng:

- **Branch:** dòng lịch sử thay đổi trong Git, thường đại diện cho một task hoặc feature.
- **Worktree:** thư mục làm việc vật lý được Git gắn với một branch/commit cụ thể.
- **Task:** đơn vị công việc do Orca điều phối và có owner, dependency, acceptance criteria.
- **Integration target:** nhánh nhận thay đổi sau Review/QA; mặc định là `dev`.

Mỗi Worker đang triển khai task cần có worktree cách ly và branch tương ứng theo policy. Không mặc định tạo một worktree dùng chung cho nhiều Worker có quyền ghi đồng thời.

## 26.3. Orca quản lý vòng đời worktree

Trong operating profile mặc định `ORCA_MANAGED`, **Leader chỉ đạo kế hoạch; Orca thực thi điều phối và là đầu mối duy nhất có thẩm quyền quản lý vòng đời Task/Worker/Worktree**. Leader gửi task plan, dependency, priority, acceptance criteria và các chỉ thị dispatch/điều chỉnh có thẩm quyền cho Orca. Orca kiểm tra điều kiện, phân bổ Worker và thực hiện lifecycle theo chỉ thị/policy. Adapter Git chỉ thực hiện các thao tác Git được Orca yêu cầu và kiểm soát, không trở thành một bộ điều phối độc lập. Orca chịu trách nhiệm quản lý:

1. Tạo worktree và branch khi task được dispatch.
2. Ghi mapping `project_id → task_id → worker_id → branch → worktree → base_commit`.
3. Kiểm tra trạng thái Git trước khi cấp worktree.
4. Đảm bảo branch được tạo từ base commit hợp lệ, thường là `dev` mới nhất hoặc commit dependency đã được xác nhận.
5. Theo dõi file thay đổi, commit và trạng thái dirty.
6. Không tự reset, xóa hoặc tái sử dụng worktree khi còn thay đổi chưa được bảo toàn.
7. Thu thập kết quả và đóng worktree theo lifecycle sau khi task đã tích hợp hoặc bị hủy.
8. Có cơ chế recovery khi Orca/runtime dừng giữa lúc tạo, cập nhật hoặc dọn worktree.

Mọi thao tác cleanup phải kiểm tra task state, Git state và artifact trước khi thực hiện.

## 26.4. Branch naming và quan hệ dependency

Branch naming phải cấu hình được, nhưng cần thể hiện được task/feature ID và mục tiêu, ví dụ:

```text
task/<task-id>-<short-description>
feature/<feature-id>-<short-description>
bugfix/<task-id>-<short-description>
```

Quy tắc:

- Branch của task độc lập thường được tạo từ `dev` mới nhất.
- Task phụ thuộc vào thay đổi chưa được tích hợp phải khai báo dependency/base commit rõ ràng; không giả định branch luôn có thể lấy trực tiếp từ `dev`.
- Khi dependency được tích hợp, task phụ thuộc phải cập nhật base theo workflow và chạy lại các kiểm tra bị ảnh hưởng.
- Không để hai Worker cùng ghi lên một branch/worktree, trừ khi có cơ chế phối hợp và ownership được phê duyệt.
- Contract, schema, migration và shared package cần owner rõ ràng hoặc cơ chế reservation/coordination.

## 26.5. Bảo vệ nhánh tích hợp

`dev` phải có policy bảo vệ:

- Cấm force-push và rewrite history thông thường.
- Cấm push trực tiếp từ Worker.
- Chỉ nhận thay đổi qua Merge Queue hoặc cơ chế tích hợp tương đương.
- Bắt buộc các status checks được khai báo cho loại thay đổi tương ứng.
- Không chấp nhận Review/QA evidence của commit cũ nếu branch đã thay đổi làm mất hiệu lực evidence.
- Mọi ngoại lệ phải có actor, lý do, approval và audit event.

---

# 27. Bổ sung quy trình Integration và Merge Queue

## 27.1. Đơn vị được phép tích hợp

Framework phải hỗ trợ tích hợp theo task hoặc feature, nhưng không được áp dụng máy móc quy tắc “mỗi task xong là phải merge”.

- Task độc lập, có thể build/test và không làm hỏng trạng thái tích hợp, có thể được merge riêng.
- Các task phụ thuộc chặt chẽ hoặc chỉ tạo thành chức năng hợp lệ khi kết hợp phải được quản lý như một Feature Integration Group.
- Không đưa code chưa hoàn chỉnh lên `dev` nếu nó làm hỏng build, contract, luồng đang hoạt động hoặc các test bắt buộc.
- Có thể tích hợp phần nền tảng tương thích ngược hoặc phần chức năng được kiểm soát bằng feature flag nếu thiết kế dự án cho phép; không tự tạo feature flag chỉ để hợp thức hóa code chưa sẵn sàng.
- Leader phải quyết định đơn vị tích hợp dựa trên dependency graph, acceptance criteria và rủi ro, đồng thời ghi lại lý do.

## 27.2. Điều kiện trước khi đưa vào Merge Queue

Một task/feature chỉ được đưa vào Merge Queue khi:

- Đã đáp ứng Definition of Ready và Definition of Done của task.
- Worker đã hoàn tất self-verification.
- Lint, typecheck, build và các test bắt buộc ở phạm vi thay đổi đều Pass.
- Independent Code Review đã Pass, không còn finding chặn.
- QA test bắt buộc đã Pass.
- Contract/dependency tương thích.
- Không có file thay đổi ngoài scope chưa được giải thích.
- Commit và evidence được liên kết, evidence còn hiệu lực.
- Không có approval bắt buộc đang chờ.
- Branch/worktree không có thay đổi chưa commit hoặc thay đổi không rõ nguồn gốc.

## 27.3. Merge Queue bắt buộc

Cần có một Merge Queue logic duy nhất cho mỗi nhánh tích hợp `dev`, kể cả khi có nhiều Worker hoàn thành đồng thời.

Quy trình chuẩn:

1. Worker bàn giao branch và artifact của task.
2. Hệ thống xác minh Review, QA và trạng thái Git.
3. Merge Queue lấy trạng thái `dev` mới nhất.
4. Tạo integration candidate hoặc thực hiện thao tác kiểm tra tương đương trên base mới nhất.
5. Kiểm tra conflict, dependency và tính tương thích.
6. Chạy lại các status checks bị ảnh hưởng trên integration candidate.
7. Chỉ merge khi candidate hợp lệ với `dev` hiện tại.
8. Ghi merge commit/SHA, task, branch nguồn, evidence và kết quả.
9. Cập nhật task sang trạng thái đã tích hợp.
10. Kích hoạt pipeline sau merge theo deployment policy.

Nếu `dev` thay đổi trong lúc candidate đang được xác minh, candidate phải được cập nhật hoặc tạo lại và chạy lại các checks có thể bị ảnh hưởng. Không dùng kết quả kiểm thử trên base cũ để mặc nhiên thông qua merge vào base mới.

## 27.4. Quy chuẩn xử lý conflict

Khi phát hiện conflict:

1. Dừng riêng candidate bị conflict; không force-push và không tự bỏ thay đổi.
2. Phân loại conflict: cùng file, contract, schema/migration, generated file, dependency hoặc thay đổi kiến trúc.
3. Leader/Integration Agent xác định owner và hướng giải quyết.
4. Giao remediation task cho Worker phù hợp hoặc người có thẩm quyền.
5. Cập nhật branch/worktree từ base mới nhất theo policy.
6. Chạy lại test, Review và evidence bị ảnh hưởng.
7. Đưa candidate trở lại Merge Queue.
8. Ghi nguyên nhân, người xử lý, số lần thử và kết quả.

Conflict lặp lại hoặc liên quan contract/architecture phải escalation; không cho Agent giải quyết bằng cách xóa hoặc ghi đè logic của phía còn lại.

## 27.5. Kiểm tra sau merge

Sau khi thay đổi được tích hợp vào `dev`:

- Ghi nhận commit SHA mới của `dev`.
- Chạy các kiểm tra integration/smoke tương ứng với phạm vi thay đổi.
- Kích hoạt deployment staging/integration nếu policy cho phép.
- Xác minh deployment hoàn tất và đúng commit.
- Chạy smoke test sau deploy.
- Nếu smoke test thất bại, mở Incident/Bug Task, tạm dừng các merge có nguy cơ làm tình trạng xấu hơn và thực hiện rollback/revert theo policy.
- Không tự động đánh dấu toàn bộ Feature/Milestone hoàn thành chỉ vì một task đã merge thành công.

## 27.6. Tự động merge có điều kiện

Tự động merge vào `dev` là hành vi được phép khi hệ thống xác minh được đầy đủ điều kiện tại mục 27.2 và Merge Queue hoàn tất thành công.

Agent không được tự tuyên bố mình có quyền merge chỉ vì đã làm xong code. Quyền merge phải được enforce ở Git provider/CI/merge service, không chỉ mô tả trong prompt.

---

# 28. Bổ sung Testing, QA Automation, Superpowers và Microsoft Playwright

## 28.1. Phân tách vai trò các lớp

Framework phải phân biệt rõ:

- **Superpowers:** lớp kỹ năng/phương pháp làm việc cho coding agent. Tận dụng các skill liên quan như TDD, systematic debugging, verification-before-completion, plan execution và code review khi runtime thực sự hỗ trợ.
- **Playwright CLI/Skills:** công cụ và hướng dẫn để coding agent tương tác với browser trong các tác vụ cần browser automation.
- **Playwright Test:** test runner để thực thi E2E/regression test có tính xác định, có report và có thể chạy trong CI.
- **Playwright MCP:** adapter tùy chọn cho các workflow cần Agent tương tác browser qua MCP; không phải dependency bắt buộc của mọi Worker.
- **Agent Team Standard:** quy định trách nhiệm, workflow, test strategy, Quality Gate, evidence, retry, escalation và điều kiện tích hợp.

Không xây lại những kỹ năng Superpowers đã có nếu có thể tái sử dụng. Không coi việc cài Superpowers là thay thế cho test runner, QA infrastructure hoặc Quality Gate.

**Superpowers là lớp kỹ năng tùy chọn, không có quyền định nghĩa hoặc thay thế workflow điều phối chuẩn của dự án.** Trong cấu hình mặc định của framework:

- Agent Team Standard là quy chuẩn vận hành bắt buộc.
- Orca là bộ điều phối duy nhất có quyền quản lý việc tạo/phân công Task, dispatch Worker, điều phối song song, quản lý Session/Worktree và trạng thái thực thi.
- Claude Code Leader được quyền phân tích, lập kế hoạch và đề xuất phân công; việc dispatch và quản lý Worker phải đi qua Orca.
- Superpowers chỉ được hỗ trợ Agent thực hiện phương pháp kỹ thuật bên trong Task đã được giao.
- Superpowers không được tự ý khởi tạo một luồng orchestration, Subagent hoặc Worker song song bên ngoài Orca.
- Superpowers không được tự ý tạo/xóa Worktree, chuyển quyền sở hữu Task, thay đổi dependency, thay đổi branch strategy, merge branch hoặc kết thúc/xóa branch.
- Khi skill hoặc hướng dẫn của Superpowers mâu thuẫn với Project Specification đã duyệt, Agent Team Standard, policy của dự án hoặc trạng thái/điều phối thực tế của Orca, Agent phải tuân theo nguồn có thẩm quyền tương ứng và báo Leader nếu cần; không được tự chọn workflow của Superpowers.
- Không được xem nội dung skill là quyền hạn. Mọi quyền thực thi phải được kiểm soát ở runtime/tool layer.

Các Superpowers skill có khả năng tạo workflow cạnh tranh với Orca, chẳng hạn skill về tạo Worktree, dispatch/điều phối Subagent song song hoặc hoàn tất/merge branch, phải được đưa vào danh sách hạn chế mặc định. Chỉ được kích hoạt một phần hoặc cho phép ngoại lệ khi chủ dự án phê duyệt rõ ràng và có adapter/policy xác định cách phối hợp với Orca. Không được tự động bật toàn bộ Superpowers skill chỉ vì đã cài plugin/package.

Các tên cấu hình như `allowed_skills`, `blocked_skills`, `skill_policy` nếu được triển khai là cấu hình do **Agent Team Standard định nghĩa**, không được mô tả nhầm thành cấu hình native sẵn có của Superpowers.

## 28.2. Tích hợp Playwright theo capability

- Hỗ trợ Playwright CLI và Skills như lựa chọn ưu tiên cho coding agent cần thao tác browser.
- Hỗ trợ Playwright Test làm nền tảng E2E/Regression khi dự án phù hợp.
- MCP là tùy chọn, chỉ bật cho role/task cần browser interaction chuyên biệt.
- Không bắt buộc mọi Agent phải cài hoặc gọi MCP.
- Runtime Adapter phải kiểm tra tool/CLI/skill thực tế đã cài và phiên bản tương thích; không giả định tool có sẵn chỉ vì model hỗ trợ.
- Browser binary, browser dependencies và Playwright CLI có thể được cài ở Agent host hoặc QA Runner dùng chung; trạng thái cài đặt phải được kiểm tra bởi `doctor`/readiness workflow.
- Test package, test configuration, fixtures và test cases thuộc project repository; không dùng một bộ test nghiệp vụ dùng chung cho mọi dự án.
- Nếu có nhiều QA Runner, cần đảm bảo phiên bản browser và môi trường test được quản lý nhất quán.

## 28.3. Phân tầng kiểm thử

Framework nên chuẩn hóa các tầng sau, nhưng cho phép từng dự án điều chỉnh:

1. **Worker self-check:** format, lint, typecheck, unit test và test cục bộ trước khi bàn giao.
2. **Task verification:** integration/contract test và test tập trung vào acceptance criteria của task.
3. **Feature acceptance:** E2E test xác minh luồng hoàn chỉnh khi các task phụ thuộc đã tích hợp.
4. **Dev integration smoke:** kiểm tra nhanh trên trạng thái `dev` sau merge/deploy.
5. **Milestone regression:** kiểm tra các luồng hiện có có nguy cơ bị ảnh hưởng bởi milestone.
6. **Project final regression:** kiểm tra toàn bộ luồng quan trọng trên phiên bản `dev` đã tích hợp trước khi chuyển sang human acceptance.
7. **Human product acceptance:** người vận hành mở URL staging/dev, đánh giá trải nghiệm thực tế và ghi nhận vấn đề UX/UI hoặc yêu cầu chưa được đáp ứng.

Không yêu cầu chạy toàn bộ regression suite sau mọi task nếu không cần thiết. Test selection phải dựa trên change impact, dependency và risk; nhưng không được bỏ qua full regression ở mốc nghiệm thu dự án đã quy định.

## 28.4. Evidence bắt buộc cho Browser Testing

QA evidence có thể bao gồm:

- Test run ID và commit SHA.
- Browser/version, operating environment và base URL/environment identifier.
- Test case/suite và kết quả Pass/Fail/Skipped.
- Screenshot khi cần.
- Playwright trace khi có lỗi hoặc khi policy yêu cầu.
- Video/log/console/network artifact khi hữu ích và được phép thu thập.
- Thời gian chạy, retry count và lỗi cuối cùng.
- Link tới task, acceptance criteria và report.

Không lưu credential, cookie, access token hoặc dữ liệu cá nhân nhạy cảm trong evidence. Có retention policy và cơ chế redaction.

## 28.5. Browser session và concurrency

Cần có Browser Session Manager hoặc cơ chế tương đương:

- Session/context riêng cho mỗi test worker hoặc job có trạng thái riêng.
- Không dùng chung cookie/local storage giữa các task không liên quan.
- Giới hạn số browser process/context và mức concurrency theo CPU/RAM.
- Có timeout, cleanup và xử lý browser crash.
- Quản lý test data và test account riêng biệt.
- Không chạy thao tác ghi/xóa/thanh toán thật trên production.
- Có môi trường test/staging và dữ liệu giả lập phù hợp.
- Không để MCP session hoặc browser profile dùng chung gây xung đột giữa các Agent.

## 28.6. Failure triage và vòng sửa lỗi

Khi test thất bại, QA phải thu thập và phân loại tối thiểu:

- Product defect.
- Test script defect.
- Environment/configuration failure.
- Flaky/intermittent test.
- Test data/setup failure.
- Dependency/API/contract mismatch.
- Browser/runtime failure.

Chỉ giao sửa product defect cho coder tương ứng. Test defect giao owner của test; environment failure giao owner môi trường; lỗi không rõ nguyên nhân được Leader/QA lead phân tích.

Có bounded retry và fix loop. Không retry vô hạn, không tự xóa test hoặc nới assertion chỉ để đạt Pass.

---

# 29. Bổ sung Model Routing và kiểm soát chi phí Testing

## 29.1. Tách thực thi test khỏi suy luận AI

Test runner phải thực thi test bằng chương trình thông thường, không cần gọi model cho mỗi test case.

Các thao tác sau không cần tiêu thụ token AI trong lúc chạy test:
- Chạy Unit/Integration/Playwright Test đã được viết sẵn.
- Tạo report theo cấu hình.
- Thu thập exit code, log và artifact.
- Tính pass/fail và tổng hợp thống kê bằng script.

AI chỉ được gọi khi cần:
- Phân tích yêu cầu và tạo/điều chỉnh test strategy.
- Viết hoặc cập nhật test code.
- Khám phá giao diện/luồng chưa có test.
- Phân loại lỗi cần suy luận.
- Debug lỗi phức tạp.
- Đánh giá chất lượng test và mức bao phủ acceptance criteria.

## 29.2. Capability-based model routing

Không hardcode một model cụ thể cho mọi hoạt động Testing. Router chọn runtime/model dựa trên:

- Độ phức tạp và rủi ro của lỗi.
- Capability cần thiết.
- Độ dài và chất lượng evidence.
- Budget/quota còn lại.
- Yêu cầu độc lập của Reviewer.
- Policy của project.

Có thể dùng model nhẹ cho tác vụ lặp lại, viết test thông thường và phân loại lỗi đơn giản; chuyển sang model lập luận mạnh hơn cho lỗi xuyên nhiều module, lỗi kiến trúc, security hoặc các trường hợp chưa giải quyết được.

Reviewer phải độc lập với Coder theo policy; không được tự động bỏ qua independent review chỉ để giảm chi phí.

## 29.3. Token/cost policy

- Không gọi AI cho một test đã có thể chạy deterministic.
- Chỉ gửi log/error summary và artifact liên quan; không mặc định gửi toàn bộ repository, toàn bộ trace hoặc mọi screenshot vào context.
- Có giới hạn kích thước evidence/context và bước lọc/redaction.
- Ghi nhận usage/chi phí theo project, task, role và test job nếu runtime/provider hỗ trợ.
- Có ngưỡng escalation, retry và dừng phân tích để tránh vòng lặp tốn token vô hạn.
- Không đặt tỷ lệ sử dụng model cố định trong core; theo dõi dữ liệu pilot để điều chỉnh.

---

# 30. Bổ sung quy trình Dev Environment và Human Project Review

## 30.1. Vai trò của môi trường `dev`

Môi trường được triển khai từ nhánh `dev` là môi trường Integration/Review (staging), phục vụ:

- Quan sát trạng thái sản phẩm đã tích hợp.
- Kiểm tra luồng xuyên ứng dụng.
- Chạy smoke/E2E test sau deployment.
- Cho người vận hành mở URL và đánh giá giao diện, trải nghiệm và mức độ hoàn thiện.
- Thu thập feedback và chuyển feedback thành Bug/Change Task.

`dev` không phải nơi Worker sửa code trực tiếp; code vẫn được làm trên các branch/worktree riêng và tích hợp qua Merge Queue.

## 30.2. Deployment metadata và tính đúng phiên bản

Mỗi deployment phải lưu:

- Git repository và commit SHA.
- Branch nguồn.
- Application/service được deploy.
- Environment.
- Build artifact/version.
- Deployment status và thời điểm.
- Test report/smoke test tương ứng.
- URL review nếu có.

Khi có nhiều deployment gần nhau:
- Có cơ chế tuần tự hóa hoặc loại bỏ deployment cũ không còn phù hợp.
- Không để một deployment của commit cũ ghi đè trạng thái mới hơn.
- Smoke test phải xác minh đúng phiên bản đã deploy.
- Nếu shared package thay đổi, phải deploy hoặc xác minh lại các application bị ảnh hưởng.

## 30.3. Human review và feedback loop

Người vận hành không cần review từng file hoặc từng commit. Framework nên cung cấp điểm review có ý nghĩa:

- Sau khi một Feature/Milestone đủ hoàn chỉnh và đã deploy.
- Khi Leader phát hiện quyết định nghiệp vụ/UX cần chủ sản phẩm xác nhận.
- Khi kết quả tự động không thể đánh giá chắc chắn.
- Khi hoàn tất final regression trên `dev`.

Feedback từ người vận hành phải được ghi thành Bug Task hoặc Change Request có acceptance criteria, owner, dependency và mức độ ưu tiên. Không sửa trực tiếp trên `dev` từ feedback thủ công.

## 30.4. Trạng thái nghiệm thu cần phân biệt

Không đồng nhất `Task Accepted`, `Integrated`, `Deployed`, `Smoke Passed`, `Feature Accepted`, `Milestone Accepted` và `Project Ready for Human Acceptance`.

Có thể bổ sung các trạng thái/event tương ứng vào workflow hiện hữu, nhưng phải đảm bảo:
- Mỗi trạng thái có điều kiện vào/ra.
- Có evidence và commit/deployment liên kết.
- Có owner chịu trách nhiệm.
- Có transition hợp lệ và audit event.
- Project không được tuyên bố hoàn tất chỉ vì tất cả branch đã merge; phải qua full regression và acceptance criteria ở cấp dự án.

---

# 31. Bổ sung các tiêu chí nghiệm thu cho kiến trúc Monorepo và Dev Integration

Các checklist sau bổ sung cho Mục 22, không thay thế các tiêu chí nghiệm thu đã có:

- [ ] Một dự án Monorepo có một Git repository tại thư mục gốc; không tạo Git lồng nhau trong các ứng dụng con.
- [ ] Có repository/application manifest mô tả app, shared packages, dependencies, commands và deployment targets.
- [ ] Có thể build/test độc lập từng ứng dụng và xác định đúng tác động của shared packages.
- [ ] Orca quản lý được mapping task ↔ worker ↔ branch ↔ worktree ↔ base commit.
- [ ] Worktree cách ly cho từng task/worker theo policy; cleanup không làm mất thay đổi chưa được bảo toàn.
- [ ] `dev` là nhánh tích hợp chung và nhánh review/staging của dự án.
- [ ] Worker không push trực tiếp lên `dev`; thay đổi chỉ được tích hợp qua Merge Queue.
- [ ] Merge Queue kiểm tra trên trạng thái `dev` mới nhất và xử lý candidate khi base thay đổi.
- [ ] Có quy trình conflict resolution, bounded retry và escalation.
- [ ] Task độc lập có thể tích hợp riêng; task phụ thuộc chặt chẽ có Feature Integration Group hoặc cơ chế tương đương.
- [ ] Sau merge có test tích hợp và deployment/smoke test theo policy.
- [ ] Deployment của từng application truy vết được đến commit SHA và đúng environment.
- [ ] Có thể chạy Unit/Integration/E2E/Regression theo tầng, có test selection dựa trên change impact.
- [ ] Playwright browser session được cô lập và quản lý concurrency.
- [ ] QA evidence có thể truy vết đến task, commit, test run và deployment.
- [ ] Superpowers được tái sử dụng như skill/methodology layer, không tạo workflow trùng lặp không cần thiết.
- [ ] Playwright CLI/Skills, Playwright Test và MCP có vai trò riêng; MCP không phải dependency bắt buộc.
- [ ] Test runner không gọi AI cho mỗi test case; AI chỉ được gọi khi cần suy luận, tạo test hoặc phân tích lỗi.
- [ ] Có quy trình người vận hành review URL staging/dev và biến feedback thành task có cấu trúc.
- [ ] Project chỉ được đánh dấu sẵn sàng nghiệm thu sau full regression và các gate cấp dự án.

# 32. Bổ sung ưu tiên triển khai

Các yêu cầu bổ sung nên được đưa vào roadmap như sau:

## P0 — Cần có trước khi chạy workflow Monorepo tự động

1. Monorepo mặc định và quy tắc một Git repository tại root.
2. Repository/application manifest.
3. Phân biệt branch, worktree, task và integration target.
4. Orca quản lý lifecycle và mapping task–branch–worktree–commit.
5. `dev` là integration/review branch; bảo vệ direct push và force-push.
6. Merge Queue với kiểm tra trên base mới nhất.
7. Quality Gate và evidence bắt buộc trước auto-merge.
8. Conflict workflow và bounded remediation.
9. Task-level Integration vs Feature-level Acceptance.
10. Test strategy và QA evidence gắn với commit.
11. Dev integration smoke test sau merge/deploy.

## P1 — Cần có để tăng độ ổn định và khả năng mở rộng

1. Playwright CLI/Skills adapter và readiness checks.
2. Playwright Test runner integration.
3. Browser Session Manager và concurrency limits.
4. Test impact analysis và regression selection.
5. Deployment metadata, path-based pipeline và shared-package impact.
6. AI Failure Triage và capability-based model routing.
7. Evidence retention, artifact redaction và QA dashboard.
8. Human review workflow theo Feature/Milestone/Project.
9. Merge Queue metrics: queue time, conflict rate, failed candidate, rework rate.
10. Tối ưu deployment concurrency và loại bỏ deployment cũ.

## P2 — Mở rộng khi có nhu cầu

1. QA Runner Service riêng và browser pool phân tán.
2. Multi-project shared QA infrastructure.
3. Policy-as-code cho merge/deployment.
4. Flaky test analytics và tự động quarantine theo approval policy.
5. Phân tích change impact liên repository.
6. Dashboard trực quan cho integration, deployment, QA và human acceptance.

---

# 33. Chỉ dẫn bổ sung dành cho Agent nâng cấp Framework

Khi triển khai các yêu cầu bổ sung tại Mục 25–32:

1. Audit khả năng Git/Worktree thực tế của Orca và adapter; không giả định tính năng chưa được xác minh.
2. Xác nhận mô hình Monorepo hiện hữu trước khi tạo hoặc di chuyển thư mục.
3. Không tự tạo Git repository lồng nhau.
4. Không đổi branch, xóa worktree hoặc rewrite history hiện hữu khi chưa kiểm tra trạng thái và approval.
5. Thiết kế `dev` integration flow theo hướng Merge Queue; không để các Worker tự merge trực tiếp.
6. Không ép mọi task phải merge ngay khi hoàn thành nếu dependency hoặc phạm vi tính năng chưa đủ điều kiện tích hợp.
7. Phân biệt kết quả test trên work branch, integration candidate, commit `dev` và deployment thực tế.
8. Không dùng Superpowers để thay thế QA infrastructure; tái sử dụng skill phù hợp và chỉ bổ sung phần còn thiếu.
9. Kiểm tra tool Playwright thực tế trên từng runtime/host; không tuyên bố CLI, browser hoặc Skill đã có sẵn khi chưa xác minh.
10. Không gọi model cho việc chạy test deterministic; dùng AI có chọn lọc cho tạo test, phân tích và debug.
11. Không coi deployment thành công là bằng chứng sản phẩm đạt yêu cầu; vẫn cần smoke test, regression và human acceptance phù hợp.
12. Triển khai theo phase, có migration, test, rollback và compatibility note.
13. Xác lập rõ Orca là authoritative orchestrator trong operating profile mặc định; không để Superpowers hoặc runtime coding agent tự mở luồng điều phối cạnh tranh.
14. Audit và phân loại Superpowers skills theo `ALLOW`, `RESTRICT`, `DISABLE` hoặc `APPROVAL_REQUIRED`; không bật tất cả skills một cách mặc định.
15. Với các skill có hành vi tạo Subagent, dispatch song song, tạo/xóa Worktree hoặc hoàn tất/merge branch, phải có policy chặn hoặc chuyển hành động tương ứng về Orca.
16. Xác minh quyền thực tế ở tool/runtime layer. Không coi prompt, README hoặc Markdown policy đơn thuần là cơ chế enforcement.
17. Kiểm thử tình huống xung đột: Superpowers skill yêu cầu tạo Worker/Worktree/merge trực tiếp trong khi Orca không cấp phép; kết quả đúng phải là Agent từ chối hành động xung đột, tiếp tục theo workflow Orca hoặc escalation.
18. Chỉ cho phép thay thế Orca bằng orchestrator khác khi chủ dự án phê duyệt rõ ràng, có migration plan, adapter tương thích, test và cập nhật operating profile.

**Nguyên tắc tích hợp cuối cùng:** Orca quản lý task, worker và worktree; mỗi Worker phát triển trong branch riêng; các thay đổi đủ điều kiện được đưa qua Merge Queue vào `dev`; `dev` là trạng thái tích hợp chung để kiểm thử, review và đánh giá toàn dự án. Superpowers hỗ trợ phương pháp làm việc bên trong Task đã được giao, không có quyền thay thế hoặc tạo luồng điều phối cạnh tranh với Orca. Playwright hỗ trợ browser automation và QA runner thực thi test có thể lặp lại. Mọi kết quả phải truy vết được từ yêu cầu đến task, commit, review, QA evidence và deployment.

# 34. Quy chuẩn thẩm quyền điều phối và xử lý xung đột với Superpowers

Mục này là quy định bắt buộc cho operating profile mặc định của Agent Team. Mục tiêu là bảo vệ workflow do chủ dự án lựa chọn, tránh việc một Skill, prompt hoặc coding agent tự thay đổi cách tổ chức và điều phối đội ngũ.

## 34.1. Workflow của chủ dự án là quy chuẩn vận hành

Workflow chỉ huy và thực thi mặc định phải được giữ nhất quán:

1. Chủ dự án cung cấp yêu cầu, mục tiêu và tài liệu đầu vào.
2. Claude Code Leader tiếp nhận yêu cầu, phân tích, làm rõ, discovery và đề xuất/thiết kế kiến trúc.
3. Leader lập kế hoạch cấp dự án/milestone, phân rã Epic/Task, xác định dependency, owner/role, priority, acceptance criteria, test strategy và phạm vi quyền.
4. **Leader gửi kế hoạch và chỉ thị thực thi cho Orca. Đây là điểm chuyển giao từ Planning/Command sang Execution Orchestration.**
5. Orca xác thực task readiness, policy, dependency, capability, quota và worker availability; sau đó tổ chức team, cấp session/worktree và dispatch Worker theo kế hoạch đã được duyệt.
6. OpenCode hoặc runtime Worker được chọn thực hiện Task trong phạm vi được giao. Team size, role mix và runtime có thể thay đổi theo nhu cầu; không cố định cho mọi dự án.
7. Worker tự kiểm tra và bàn giao kết quả/evidence về Orca theo contract.
8. Orca điều phối Reviewer độc lập và QA theo workflow, thu thập kết quả và cập nhật task state.
9. Task/Feature chỉ được đưa vào Merge Queue khi đạt Quality Gate; Orca điều phối quy trình tích hợp qua thành phần có quyền tương ứng.
10. Merge Queue tích hợp thay đổi hợp lệ vào `dev`.
11. Orca cập nhật execution state, evidence và báo cáo cho Leader. Leader xử lý quyết định vượt scope, kiến trúc, dependency, blocker nghiêm trọng hoặc yêu cầu thay đổi.
12. Các kiểm tra tích hợp, deployment smoke test, Feature/Milestone Regression và Project Regression được thực hiện theo Project Profile/policy.
13. Người vận hành đánh giá sản phẩm trên môi trường dev/staging được dự án cấu hình tại các mốc phù hợp.

**Ranh giới:** Leader không tự dispatch hoặc quản lý Worker/Worktree ngoài Orca. Orca không tự thay đổi mục tiêu, phạm vi, kiến trúc hoặc acceptance criteria đã được duyệt. Orca có thể tự xử lý các quyết định vận hành trong phạm vi được giao; mọi thay đổi vượt ranh giới phải trả Leader để quyết định.

Superpowers không được tự ý thay thế, đảo thứ tự hoặc bỏ qua các bước trên. Thay đổi workflow chỉ có hiệu lực khi chủ dự án phê duyệt và Agent Team Standard được cập nhật tương ứng.

## 34.2. Phân định thẩm quyền

| Thành phần | Thẩm quyền | Không được tự ý thực hiện |
|---|---|---|
| Chủ dự án | Quyết định cuối cùng về mục tiêu, phạm vi, ngoại lệ và thay đổi workflow | Không áp dụng |
| Approved Project Specification / ADR | Xác định sản phẩm, yêu cầu và quyết định kỹ thuật đã duyệt | Không tự thay đổi nếu chưa qua change workflow |
| Agent Team Standard | Quy định vai trò, lifecycle, policy, Quality Gate và operating workflow | Không tự suy diễn nghiệp vụ riêng của sản phẩm |
| Claude Code Leader | Planning/Command Authority: phân tích, kiến trúc, lập Task DAG, xác định scope/priority/acceptance criteria và gửi chỉ thị thực thi cho Orca; xử lý quyết định/escalation | Không tự bypass Orca để dispatch, tạo Worker/Session hoặc quản lý Worktree trong `ORCA_MANAGED` |
| Orca | Execution Orchestration Authority: orchestrator duy nhất của Run; xác thực readiness, tổ chức team, dispatch, quản lý task execution, dependency, worker/session/worktree lifecycle, concurrency, retry và handoff theo kế hoạch/policy | Không tự thay đổi mục tiêu, scope, kiến trúc, product requirement hoặc acceptance criteria đã duyệt; không tự vượt approval gate |
| OpenCode Worker | Thực hiện Task trong branch/worktree được cấp, kiểm tra và bàn giao | Không tự đổi scope, owner, dependency, branch strategy hoặc merge vào `dev` |
| Reviewer / QA | Đánh giá độc lập theo tiêu chí và cung cấp evidence | Không tự sửa yêu cầu hoặc bỏ Quality Gate |
| Superpowers | Cung cấp skill/phương pháp hỗ trợ thực hiện Task | Không có quyền điều phối, cấp quyền, thay đổi workflow hoặc ghi đè nguồn có thẩm quyền |
| Playwright / Test Runner | Thực thi kiểm thử và tạo kết quả/evidence | Không tự quyết định chấp nhận sản phẩm hoặc thay đổi task state ngoài contract |

## 34.3. Thứ tự ưu tiên khi có xung đột

Không dùng một thứ tự ưu tiên duy nhất để trộn lẫn yêu cầu sản phẩm và quyền điều phối. Phải áp dụng theo đúng loại quyết định:

**Đối với sản phẩm và kỹ thuật:**

1. Quyết định/đặc tả mới nhất đã được chủ dự án phê duyệt.
2. Project Specification, Contract và ADR đã duyệt.
3. Agent Team Standard ở phần quy định kỹ thuật/quy trình chung.
4. Đề xuất hoặc phương pháp từ Superpowers.
5. Suy luận riêng của Agent.

**Đối với điều phối và quyền thực thi:**

1. Quyết định/approval rõ ràng của chủ dự án.
2. Agent Team Standard và policy vận hành đang có hiệu lực.
3. Trạng thái, quyền và lệnh điều phối thực tế của Orca.
4. Task contract và chỉ thị của Leader trong phạm vi được Orca/policy chấp nhận.
5. Superpowers skill hoặc suy luận riêng của Worker.

Project Specification quyết định sản phẩm phải đáp ứng điều gì; Agent Team Standard và Orca quyết định công việc được tổ chức, cấp quyền và thực thi như thế nào. Superpowers không được sử dụng để đảo ngược hai loại thẩm quyền này.

## 34.4. Quy tắc xử lý xung đột cụ thể

Khi Superpowers đề xuất hoặc yêu cầu một hành động không phù hợp workflow hiện tại:

- Nếu yêu cầu tạo Subagent/Worker hoặc dispatch công việc song song: không thực hiện trực tiếp; tạo đề xuất cho Leader và để Orca quyết định dispatch.
- Nếu yêu cầu tạo, chuyển hoặc xóa Worktree: không tự thực hiện; yêu cầu Orca cấp hoặc xử lý Worktree.
- Nếu yêu cầu đổi branch, rebase, merge, push hoặc xóa branch: tuân thủ Git policy; thao tác tích hợp phải đi qua Merge Queue.
- Nếu yêu cầu bỏ qua Review, Testing, Acceptance Criteria hoặc Quality Gate: từ chối và giữ nguyên gate.
- Nếu yêu cầu thay đổi kiến trúc, database, API contract, UX/UI hoặc yêu cầu sản phẩm đã duyệt: tạo đề xuất Change Request/ADR và chờ phê duyệt.
- Nếu skill yêu cầu quy trình khác với thứ tự Task lifecycle của Agent Team Standard: giữ nguyên lifecycle của framework.
- Nếu không xác định được hành động có xung đột hay không: dừng hành động có side effect và hỏi Leader/escalate; không tự chọn cách làm của Superpowers.

Không được dùng lý do “Superpowers yêu cầu” hoặc “skill đề xuất” làm căn cứ để bypass workflow.

## 34.5. Chính sách phân loại Superpowers Skills

Framework cần có danh sách skill policy theo từng runtime/role. Danh sách phải được audit khi cài đặt hoặc nâng cấp Superpowers, vì tên và capability của skill có thể thay đổi theo phiên bản.

Phân loại mặc định tham khảo:

| Nhóm skill/hành vi | Chính sách mặc định |
|---|---|
| TDD, systematic debugging, verification | `ALLOW` trong phạm vi Task |
| Viết kế hoạch con cho Task đã được giao | `ALLOW` nếu không thay thế kế hoạch/Task contract của Leader |
| Brainstorming | `ALLOW` cho discovery; kết quả chỉ là đề xuất cho đến khi được duyệt |
| Requesting/receiving code review | `ALLOW` theo workflow Review của framework |
| Tạo và quản lý Worktree | `RESTRICT`; chỉ Orca/adapter được cấp quyền thực hiện |
| Dispatch/điều phối Subagent song song | `DISABLE` mặc định; chỉ Orca điều phối |
| Subagent-driven development có orchestration riêng | `DISABLE` mặc định |
| Kết thúc branch, merge, push, xóa branch/worktree | `RESTRICT`; chuyển qua Git policy và Merge Queue |
| Bất kỳ skill nào có side effect ngoài Task scope | `APPROVAL_REQUIRED` hoặc `DENY` theo policy |

Đây là phân loại do Agent Team Standard áp dụng lên việc sử dụng Skills, không phải tuyên bố rằng Superpowers có sẵn các trạng thái cấu hình native tương ứng.

## 34.6. Enforcement ở runtime/tool layer

Để bảo đảm quy tắc không chỉ nằm trên giấy, Agent nâng cấp phải thiết kế quyền kỹ thuật tương ứng:

- Worker không được cấp quyền trực tiếp để merge vào `dev`, force-push, xóa branch tích hợp hoặc bypass Merge Queue.
- Worker không được tự tạo/xóa Worktree ngoài cơ chế Orca quản lý.
- Worker không được tự dispatch Subagent/Worker khác nếu capability đó không được cấp.
- Các thao tác Git có side effect phải thông qua adapter/service được policy cho phép.
- Chỉ Merge Queue/Integration service có credential/quyền cần thiết để tích hợp vào `dev`.
- Nếu runtime không thể enforce một quyền riêng lẻ, phải dùng sandbox, wrapper command, tool allowlist/denylist hoặc cơ chế tương đương; nếu vẫn không thể đảm bảo, phải ghi rõ hạn chế và không tuyên bố đã enforce.
- Prompt/Skill instructions là lớp hướng dẫn, không thay thế kiểm soát quyền ở tool layer.
- Mọi lần từ chối hành động do policy, lần yêu cầu approval và ngoại lệ được phê duyệt phải có audit event.

## 34.7. Kiểm thử tính tuân thủ

Framework phải có policy/adapter tests để chứng minh:

1. Worker không thể tự tạo hoặc dispatch Subagent ngoài Orca.
2. Worker không thể tự quản lý Worktree ngoài quyền được cấp.
3. Worker không thể merge trực tiếp vào `dev`.
4. Superpowers skill không thể bỏ qua Review, QA hoặc Quality Gate.
5. Superpowers skill không thể ghi đè Project Specification đã duyệt.
6. Khi phát hiện xung đột, Agent dừng hành động có side effect và chuyển Leader/Orca xử lý.
7. Orca vẫn là đầu mối duy nhất quản lý Worker lifecycle trong operating profile mặc định.
8. Chỉ thay đổi workflow sau approval mới làm thay đổi hành vi điều phối.

**Quy tắc không được vi phạm:** Superpowers có thể hướng dẫn Agent cách thực hiện công việc, nhưng không được quyết định ai làm việc, ai được dispatch, ai sở hữu Worktree, khi nào merge hoặc gate nào được bỏ qua. Những quyết định này thuộc workflow Agent Team Standard và cơ chế điều phối Orca do chủ dự án lựa chọn.

---

# 35. Xác định bản chất Framework và ranh giới giữa Core với từng dự án

Mục này làm rõ phạm vi để tránh việc Agent hiểu nhầm `agent-team-standard` là bộ khung cố định cho một sản phẩm.

## 35.1. Đây là framework dùng chung cho nhiều dự án

`agent-team-standard` là **bộ khung quy trình và vận hành cho một đội Agent Teams phát triển phần mềm liên tục**. Nó phải có khả năng được tái sử dụng cho nhiều dự án khác nhau, ví dụ web application, mobile application, e-commerce, ERP, marketplace, fintech, crypto platform, CMS, internal tool hoặc các loại hệ thống khác.

Các ví dụ trên chỉ minh họa phạm vi áp dụng, không phải danh sách domain được hardcode hoặc sản phẩm mà framework phải xây sẵn.

Framework không được chứa sẵn:
- Business logic của một sản phẩm.
- Danh sách module/domain cố định.
- Database schema, API contract hoặc event contract của một dự án cụ thể.
- UI/UX flow hoặc acceptance criteria của một sản phẩm cụ thể.
- Stack, package manager, framework hoặc deployment provider bắt buộc cho mọi dự án.
- Số lượng Agent, danh sách Worker hoặc model cố định.

Framework phải cung cấp cơ chế để mỗi dự án khai báo các nội dung trên khi bootstrap/discovery.

## 35.2. Phân tầng cấu hình

Phải phân biệt ít nhất ba tầng:

1. **Framework Core:** role contract tổng quát, task lifecycle, governance, policy, schema nền, workflow, quality gate, orchestration contract, safety và validation.
2. **Project Profile/Overlay:** yêu cầu, domain, architecture, stack, repository/application manifest, module ownership, coding convention, API/data contract, role needs, runtime/model routing, quyền, QA/test strategy và delivery rules của một dự án.
3. **Runtime/Environment Configuration:** endpoint, credential reference, CLI version, adapter settings, worker capacity, queue/state-store connection, CI environment và các thông số triển khai thực tế.

Project Profile không được sao chép hoặc fork toàn bộ Core. Nó chỉ khai báo phần riêng của dự án và tham chiếu các contract chung.

## 35.3. Cơ chế mở rộng

Framework phải cho phép mở rộng bằng cấu hình, schema extension, adapter, plugin/hook, project-owned skill hoặc tài liệu dự án theo contract. Mỗi extension cần khai báo:
- ID/name và version.
- Phạm vi áp dụng.
- Capability/role/runtime liên quan.
- Input/output contract.
- Permissions và side effects.
- Dependencies/compatibility.
- Validation/conformance tests.
- Owner và cách disable/rollback.

Không sửa Core chỉ để phục vụ một dự án nếu cấu hình hoặc extension có thể giải quyết. Không cho extension/project override vô hiệu hóa safety policy, audit, permission enforcement hoặc mandatory quality gates của framework nếu không có approval rõ ràng và policy exception có kiểm soát.

## 35.4. Dynamic team composition

Framework không được giả định một team có số lượng Agent cố định, ví dụ luôn có một Leader, ba Coder, một Reviewer và một QA Worker ở mọi dự án/task. Framework định nghĩa các role/capability có thể sử dụng; Leader lựa chọn team composition theo task graph, độ phức tạp, dependency, rủi ro, deadline và budget. Orca thực thi việc cấp Worker/runtime và concurrency theo kế hoạch, quota, resource và policy.

Có thể dùng một Worker cho nhiều role tuần tự hoặc nhiều Worker chuyên biệt song song nếu runtime, tính độc lập và policy cho phép. Vai trò Review/QA phải bảo đảm tính độc lập theo quality policy, không nhất thiết phải tương ứng với một model hoặc máy chạy cố định.

## 35.5. Monorepo không đồng nghĩa với dự án cố định

Monorepo là operating pattern mặc định được hỗ trợ/ưu tiên khi nhiều ứng dụng thuộc cùng một sản phẩm và cần quản lý chung. Đây không phải cấu trúc thư mục bắt buộc cho mọi project. Framework vẫn phải hỗ trợ repository hiện hữu, single application và multi-repository khi có lý do hợp lệ. Project Profile quyết định repository mode; bootstrap không tự tạo backend/frontend/admin nếu dự án không yêu cầu.

## 35.6. “Liên tục 24/7” là năng lực vận hành, không phải lời hứa từ prompt

Framework phải định nghĩa workflow và contract để hỗ trợ hoạt động liên tục. Việc thật sự chạy 24/7 còn phụ thuộc vào orchestration runtime, durable state/queue, scheduler, worker supervision, credential, network, host availability, quota, CI/QA runner và recovery infrastructure đã được triển khai, cấu hình và kiểm thử.

Không tuyên bố hệ thống chạy 24/7 chỉ vì có prompt, Agent definition hoặc tài liệu workflow. Phải phân biệt `DESIGNED`, `IMPLEMENTED`, `CONFIGURED`, `VALIDATED` và `OPERATIONAL`.

---

# 36. Operating Model mặc định: Leader chỉ đạo → Orca điều phối → Agent Team thực thi

Đây là luồng ưu tiên và là operating profile mặc định của framework trong môi trường hiện tại.

## 36.1. Luồng điều hành cấp cao

```text
Project Owner / User
        │ yêu cầu, mục tiêu, tài liệu
        ▼
Claude Code Leader
        │ phân tích, kiến trúc, plan, Task DAG,
        │ acceptance criteria, priority, constraints
        │ CHỈ ĐẠO / GỬI EXECUTION PLAN
        ▼
Orca — Sole Orchestrator for the Run
        │ validate readiness/policy/dependencies
        │ compose team, allocate workers, dispatch
        │ manage sessions, worktrees, task states
        ▼
Agent Team — Workers / Specialists
        │ implement, self-check, report evidence
        ▼
Orca
        │ coordinate independent review and QA
        │ collect evidence, route fixes, manage integration
        ▼
Review / QA / Merge Queue
        │ verified results and integration status
        ▼
Orca ───────────────► Claude Code Leader
        execution status       decisions / blockers /
        evidence / escalation  architecture or scope changes
```

## 36.2. Trách nhiệm của Leader

Leader là đầu mối chịu trách nhiệm về chất lượng kế hoạch và quyết định kỹ thuật cấp cao. Leader phải:
- Hiểu và làm rõ yêu cầu của chủ dự án.
- Khảo sát repository và project context.
- Thiết kế/đề xuất kiến trúc phù hợp dự án.
- Phân rã project thành milestone/epic/task/subtask khi cần.
- Xây dependency graph và xác định task có thể chạy song song.
- Chỉ định role/capability, tiêu chí nghiệm thu, priority, file/module scope, test strategy và giới hạn quyền.
- Gửi kế hoạch/chỉ thị dispatch cho Orca.
- Theo dõi báo cáo và evidence ở decision gates.
- Quyết định hoặc yêu cầu phê duyệt khi có thay đổi scope, architecture, contract, requirement, dependency quan trọng hoặc blocker vượt quyền vận hành của Orca.

Leader không cần trực tiếp theo dõi từng thao tác nhỏ hoặc tự dispatch từng Worker. Hoạt động của Leader nên event-driven tại planning, decision, blocker và milestone gates, không phải polling liên tục.

## 36.3. Trách nhiệm của Orca

Orca là orchestrator duy nhất của một Run trong `ORCA_MANAGED`. Orca phải:
- Tiếp nhận và xác thực execution plan từ Leader.
- Kiểm tra Definition of Ready, dependency, policy, permission, quota, capability và runtime availability.
- Báo Leader khi kế hoạch thiếu thông tin, mâu thuẫn hoặc vượt giới hạn; không tự bịa yêu cầu.
- Điều phối team composition và dispatch các task ready.
- Quản lý Worker/Session/Worktree/Branch lifecycle và mapping.
- Theo dõi concurrency, heartbeat, timeout, retry, cancellation, checkpoint và handoff.
- Tiếp nhận kết quả, yêu cầu self-verification, chuyển Review/QA và thu thập evidence.
- Quản lý queue/integration workflow theo policy; chỉ thực hiện side effect khi có quyền kỹ thuật tương ứng.
- Báo cáo status, blocker, result và evidence về Leader.

Orca có thể tự quyết định các chi tiết vận hành nằm trong execution plan và policy (ví dụ chọn Worker sẵn sàng có capability phù hợp, thứ tự dispatch giữa các task đã ready, retry hợp lệ). Orca phải escalation thay vì tự quyết định nếu cần đổi mục tiêu, scope, kiến trúc, acceptance criteria hoặc dependency cấp cao.

## 36.4. Trách nhiệm của Worker, Reviewer và QA

- Worker chỉ thực hiện task đã được Orca dispatch và được gắn owner, context, scope, permission cùng acceptance criteria.
- Worker không tự mở team/orchestrator cạnh tranh, không tự đổi owner/dependency/scope và không tự merge vào `dev`.
- Reviewer đánh giá độc lập với Coder theo policy.
- QA chạy deterministic tests bằng test runner khi có thể; AI chỉ tham gia khi cần tạo/điều chỉnh test, khám phá hoặc phân tích lỗi.
- Kết quả phải trả về Orca bằng artifact/evidence có thể truy vết; lời tự báo cáo không thay thế evidence.

## 36.5. Quy tắc một orchestrator

Mỗi execution Run chỉ có đúng một authoritative orchestrator. Mặc định là Orca. Claude Code Leader không phải orchestrator thứ hai; Leader giữ quyền planning/command và gửi chỉ thị cho Orca. Không cho phép Claude Code Agent Teams, OpenCode subagents, Superpowers orchestration hoặc công cụ khác đồng thời quản lý lifecycle của cùng Run, trừ khi một operating profile khác đã được chủ dự án phê duyệt, có adapter/conformance tests và migration rõ ràng.

---

# 37. Tiêu chí nghiệm thu bổ sung cho tính tái sử dụng và luồng chỉ huy

- [ ] Framework Core không chứa business logic hoặc cấu hình sản phẩm cụ thể.
- [ ] Có Project Profile/Overlay để khai báo yêu cầu, domain, stack, kiến trúc, repository, roles, routing, permissions và test strategy theo từng dự án.
- [ ] Có extension contract/version/validation; project-specific customization không buộc phải fork Core.
- [ ] Có thể bootstrap nhiều loại dự án khác nhau mà không tự sinh module/ứng dụng không được yêu cầu.
- [ ] Team composition và Worker count được xác định động theo task/project; không hardcode một team size chung.
- [ ] Có thể thay runtime/model qua adapter và routing config mà không sửa core workflow nếu capability contract vẫn tương thích.
- [ ] `ORCA_MANAGED` là operating profile mặc định; đúng một orchestrator quản lý mỗi Run.
- [ ] Leader tạo kế hoạch, DAG, acceptance criteria và gửi chỉ thị thực thi cho Orca.
- [ ] Orca xác thực kế hoạch, dispatch và quản lý Worker/Session/Worktree/task execution.
- [ ] Orca không tự thay đổi scope, product requirement, architecture hoặc acceptance criteria đã duyệt.
- [ ] Leader không bypass Orca để trực tiếp điều phối Worker/Worktree trong profile mặc định.
- [ ] Orca có cơ chế báo cáo, checkpoint, escalation và handoff về Leader.
- [ ] Có test chứng minh không xảy ra hai orchestrator cùng quản lý một Run.
- [ ] Tài liệu phân biệt rõ năng lực được thiết kế, được triển khai, được cấu hình, được kiểm chứng và đang vận hành.
- [ ] Không tuyên bố 24/7 operational nếu chưa có persistence, durable queue, scheduler, supervision, recovery và test bằng chứng.



---

# 38. Git Branch Permissions — Quyền commit, push và merge của Worker

Mục này làm rõ sự khác nhau giữa quyền làm việc trên task branch và quyền tích hợp vào nhánh dùng chung. Đây là quy định chuẩn cho `ORCA_MANAGED`.

## 38.1. Worker được phép commit và push task branch

Worker **được phép commit và push lên branch riêng của task** nếu đồng thời thỏa mãn:

- Branch được Orca cấp hoặc đăng ký trong task contract.
- Branch thuộc đúng repository/project và đúng task/feature được giao.
- Worker chỉ push các commit thuộc phạm vi task và file ownership đã khai báo.
- Không force-push, không rewrite history đã chia sẻ, không xóa branch và không thay đổi branch protection.
- Không push trực tiếp vào `dev`, `main`, release branch hoặc branch tích hợp được bảo vệ.
- Commit message/metadata có task ID hoặc correlation ID theo convention của dự án.
- Trước khi bàn giao, Worker báo commit SHA, test evidence, thay đổi ngoài dự kiến (nếu có) và trạng thái working tree.

Nếu runtime không thể giới hạn quyền push theo branch, phải dùng Git provider permissions, bot credential, wrapper hoặc cơ chế tương đương. Không được coi prompt là enforcement. Nếu không thể enforce an toàn, Worker chỉ được tạo patch/artifact để Orca hoặc integration service thực hiện push.

## 38.2. Worker không có quyền merge vào nhánh tích hợp

Worker không được tự merge task branch vào `dev`, `main` hoặc release branch. Worker cũng không được:

- Bypass required checks hoặc branch protection.
- Dùng credential của Merge Queue/Integrator.
- Tự approve review của chính mình.
- Thay đổi required reviewers/status checks để làm merge pass.
- Tự đóng task như đã tích hợp chỉ vì đã push branch.

Quyền merge vào `dev` thuộc Merge Queue/Integration service được Orca điều phối. Quyền promote lên `main` thuộc production promotion workflow theo Mục 41.

## 38.3. Task branch lifecycle

- Branch được tạo từ base commit phù hợp theo dependency plan; thông thường là `dev` mới nhất.
- Orca lưu mapping task ↔ branch ↔ worktree ↔ worker ↔ base SHA ↔ commit SHA.
- Branch phải được giữ lại theo retention policy sau merge để audit/recovery; chỉ cleanup khi xác nhận không còn thay đổi chưa bảo toàn và không có process đang sử dụng.
- Task bị hủy phải có quyết định rõ về giữ, archive hoặc xóa branch; không tự động xóa khi trạng thái Git chưa được xác minh.
- Task phụ thuộc vào task chưa merge phải khai báo base/dependency branch hoặc chờ dependency được tích hợp; không giả định mọi task đều độc lập.

---

# 39. Conflict Resolution — Phân quyền xử lý Git Conflict

Mục tiêu là tự động xử lý conflict thông thường nhưng không cho Worker tự ý làm mất hoặc thay đổi ý nghĩa của code từ nhánh khác.

## 39.1. Phân loại conflict

Mỗi conflict phải được phân loại tối thiểu:

1. `TEXTUAL`: cùng vùng dòng/file, có thể xác định rõ thay đổi cần giữ.
2. `DEPENDENCY_ORDER`: conflict do base branch hoặc dependency chưa được cập nhật.
3. `GENERATED`: lockfile, generated code, snapshot hoặc artifact có quy tắc regenerate rõ ràng.
4. `CONTRACT`: API, schema, event, shared types hoặc interface giữa module/service.
5. `DATABASE`: schema, migration, seed, data compatibility hoặc migration ordering.
6. `BUSINESS_LOGIC`: hai thay đổi có ý nghĩa nghiệp vụ cần đối chiếu.
7. `ARCHITECTURE`: ownership, module boundary, cross-cutting design hoặc quyết định kiến trúc.
8. `UNKNOWN`: chưa xác định được tác động.

## 39.2. Worker được phép tự xử lý trong phạm vi hẹp

Worker có thể cập nhật/rebase task branch và xử lý conflict trên **task branch/worktree của chính mình** khi:

- Conflict chỉ mang tính textual hoặc generated có quy tắc rõ.
- Không phải tự chọn giữa hai hành vi nghiệp vụ khác nhau.
- Không thay đổi API/data/event contract hoặc kiến trúc đã duyệt.
- Không xóa test, giảm assertion, bỏ validation hoặc loại bỏ thay đổi của nhánh khác chỉ để hết conflict.
- Sau xử lý phải chạy lại test liên quan, báo cáo conflict resolution và tạo evidence mới.

Nếu Worker không thể chứng minh kết quả tương đương với yêu cầu/contract, phải dừng và escalation.

## 39.3. Integrator xử lý conflict trong môi trường cô lập

Đối với conflict phát sinh khi Merge Queue tích hợp candidate vào `dev`:

- Orca tạo Integration/Remediation task và cấp integration worktree cô lập.
- Integrator Agent hoặc Worker được chỉ định xử lý candidate; không sửa trực tiếp `dev`.
- Integrator phải xem xét cả hai phía, commit history, task contract, acceptance criteria và test evidence.
- Integrator không được tự quyết định thay đổi business behavior, contract, database semantics hoặc architecture.
- Sau khi giải quyết, phải chạy lại các test bị ảnh hưởng, independent review và đưa candidate trở lại Merge Queue.

## 39.4. Bắt buộc escalation

Phải báo Leader (và yêu cầu Project Owner approval nếu vượt quyền đã ủy quyền) khi conflict liên quan:

- Business logic hoặc kết quả người dùng nhìn thấy.
- API/data/event contract dùng chung.
- Database migration, dữ liệu hiện hữu hoặc backward compatibility.
- Shared package ảnh hưởng nhiều ứng dụng.
- Security, permission, authentication/authorization hoặc secret handling.
- Kiến trúc, module ownership hoặc thay đổi scope.
- Không thể xác định thay đổi nào là source of truth.
- Conflict lặp lại vượt retry limit hoặc có nguy cơ mất dữ liệu.

Không được “giải quyết conflict” bằng cách chọn ours/theirs hàng loạt mà không hiểu ngữ nghĩa. Không force-push lên branch dùng chung. Mọi conflict resolution phải có audit trail: branch/base SHA, file, loại conflict, người/Agent xử lý, quyết định, commit kết quả và test evidence.

---

# 40. Staging Deployment và Project Owner Acceptance

## 40.1. Vai trò của `dev`

`dev` là nhánh tích hợp và nguồn triển khai môi trường Integration/Review (staging) theo cấu hình Project Profile. Khi một candidate đã được Merge Queue tích hợp vào `dev`, pipeline có thể tự động deploy các application/service bị ảnh hưởng.

Framework không được hardcode Vercel hoặc Railway vào Core. Project Profile có thể cấu hình Vercel Preview/Production, Railway Staging/Production hoặc nhà cung cấp khác. Các tên Vercel và Railway trong tài liệu này chỉ là ví dụ triển khai, không phải dependency bắt buộc.

## 40.2. Deployment phải truy vết được

Mỗi deployment record phải lưu tối thiểu:

- Project/repository ID.
- Branch và commit SHA thực tế được build/deploy.
- Application/service và build artifact/version.
- Environment (`preview`, `staging`, `production` hoặc tên do project khai báo).
- Deployment provider và deployment ID nếu có.
- URL/endpoint review nếu được phép lưu.
- Thời gian bắt đầu/kết thúc, status và lỗi.
- Migration/seed operation liên quan và kết quả (không lưu secret).
- Smoke/E2E test run ID và evidence tương ứng.

Pipeline phải xác minh deployment đang chạy đúng commit SHA dự kiến. Deployment thành công của một commit cũ không được ghi đè hoặc báo là trạng thái mới nhất khi `dev` đã tiến lên commit khác.

## 40.3. Kiểm thử tự động sau deployment

Sau khi staging deploy thành công:

1. Kiểm tra deployment health và đúng commit SHA.
2. Chạy smoke test cấp service/application.
3. Chạy API/contract test và E2E các luồng quan trọng theo Project Profile.
4. Kiểm tra log/error/critical telemetry trong phạm vi có thể truy cập.
5. Kiểm tra database migration và backward compatibility nếu có thay đổi dữ liệu.
6. Xác minh các application bị ảnh hưởng bởi shared package/contract đã được build/deploy/test phù hợp.
7. Ghi evidence gắn với deployment ID và commit SHA.

HTTP 200 hoặc trạng thái “deployment ready” không đủ để kết luận sản phẩm hoạt động đúng. Test phải kiểm tra hành vi và acceptance criteria có ý nghĩa.

## 40.4. Human Acceptance — Chủ dự án đánh giá sản phẩm qua URL

Mục tiêu vận hành là để Project Owner tập trung vào kết quả thực tế của sản phẩm, không phải theo dõi từng Worker hoặc từng file.

Khi một Feature/Milestone hoặc Project đạt điều kiện review, Orca/Leader phải cung cấp một bản tóm tắt dễ kiểm tra gồm:

- URL staging/preview tương ứng và environment.
- Commit SHA/build/deployment ID.
- Những tính năng/luồng đã hoàn tất.
- Acceptance criteria đã đạt/chưa đạt.
- Kết quả smoke/E2E/regression và link evidence.
- Known issues, giới hạn, giả định và nội dung cần Owner quyết định.
- Các tài khoản/test data an toàn nếu cần; tuyệt đối không gửi secret production.

Project Owner kiểm tra giao diện, trải nghiệm và luồng sản phẩm thực tế. Feedback phải được chuyển thành Bug/Change Request có task ID, priority, owner, acceptance criteria và dependency. Không sửa trực tiếp trên `dev` bằng thao tác thủ công không có audit.

## 40.5. Điều kiện Project Ready for Acceptance

Không được tuyên bố dự án sẵn sàng nghiệm thu chỉ vì tất cả task đã merge. Tối thiểu cần:

- Các task/milestone trong scope đã có trạng thái hoàn tất hợp lệ.
- Final regression theo Project Profile đã Pass.
- Các critical/high defects đã được xử lý hoặc có waiver được phê duyệt.
- Deployment staging đang chạy đúng commit SHA được đánh giá.
- Smoke/E2E test bắt buộc đã Pass.
- Migration/data compatibility được xác minh nếu áp dụng.
- Security/permission checks bắt buộc đã Pass.
- Known issues và giới hạn được công khai.
- Có URL và evidence để Project Owner kiểm tra.

Trạng thái phải phân biệt `INTEGRATED`, `DEPLOYED_TO_STAGING`, `STAGING_SMOKE_PASSED`, `READY_FOR_OWNER_ACCEPTANCE`, `OWNER_ACCEPTED` và `REJECTED/CHANGES_REQUESTED` hoặc trạng thái tương đương.

---

# 41. Production Promotion — Quy trình đưa `dev` lên `main`

## 41.1. Nguyên tắc môi trường và nhánh

Workflow mặc định:

- `task/*`, `feature/*`, `bugfix/*`: nhánh làm việc riêng.
- `dev`: integration/staging branch; tự động tích hợp có điều kiện qua Merge Queue và triển khai staging theo Project Profile.
- `main`: production branch; được bảo vệ, không nhận push trực tiếp từ Worker và không phải nơi thử nghiệm.

`dev` có thể tiếp tục nhận task mới trong khi một candidate đang được Owner đánh giá. Vì vậy, **không được mặc định merge toàn bộ HEAD mới nhất của `dev` lên `main`** nếu commit đó chưa được kiểm thử và phê duyệt.

## 41.2. Promotion Candidate bất biến

Khi Project Owner chấp thuận một phiên bản staging:

1. Ghi nhận chính xác commit SHA (hoặc release tag trỏ tới SHA) đang được staging deploy và đã được kiểm thử.
2. Xác minh smoke/E2E/regression evidence tham chiếu đúng SHA đó.
3. Tạo `Promotion Candidate` bất biến gồm source SHA, release metadata, deployment evidence, QA evidence, migration plan và approval record.
4. Kiểm tra trạng thái `dev` hiện tại so với candidate SHA.
5. Không tự ý lấy thêm các commit mới hơn từ `dev` vào candidate.

Nếu `dev` đã tiến lên sau SHA được Owner chấp thuận, có hai lựa chọn hợp lệ:

- Promote đúng SHA đã được chấp thuận bằng release branch/tag hoặc quy trình cherry-pick/merge được kiểm soát, bảo đảm lịch sử và dependency hợp lệ; hoặc
- Tạo candidate mới từ trạng thái `dev` mới hơn, deploy staging lại, chạy lại các kiểm tra bị ảnh hưởng và yêu cầu Owner chấp thuận lại.

Không được âm thầm promote một commit khác với commit Owner đã kiểm tra.

## 41.3. Approval Gate trước production

Production promotion mặc định yêu cầu Project Owner approval rõ ràng. Approval phải xác định:

- Project/repository.
- Candidate commit SHA/release tag.
- Environment đích.
- Danh sách service/application sẽ deploy.
- Migration/destructive operation nếu có.
- Kết quả QA và staging acceptance.
- Người phê duyệt và thời điểm.

Không được suy diễn approval từ câu “trông ổn”, trạng thái task hoàn tất hoặc việc Owner đã xem một URL khác commit. Nếu dự án muốn tự động production deploy không cần approval, phải có policy riêng được Owner phê duyệt, phạm vi rủi ro rõ và rollback đã kiểm chứng; mặc định framework không bật chế độ này.

## 41.4. Quy trình promotion

1. Orca/Release Manager xác minh candidate đủ điều kiện.
2. Xác minh QA evidence và Owner approval gắn đúng SHA.
3. Kiểm tra main protection, required checks và migration readiness.
4. Tạo release artifact từ đúng source SHA; không rebuild từ source đã thay đổi mà không ghi nhận provenance.
5. Merge/promote qua release workflow được cấu hình; không cho Worker push trực tiếp vào `main`.
6. Deploy production theo thứ tự service/dependency được khai báo.
7. Xác minh production deployment ID, version và commit SHA.
8. Chạy production smoke test an toàn, không tạo giao dịch hoặc thao tác phá hủy thật ngoài phạm vi cho phép.
9. Theo dõi error/health/critical telemetry trong thời gian observation window được Project Profile quy định.
10. Ghi release record, approval, deployment, QA evidence và kết quả.

## 41.5. Rollback và incident

Project Profile phải khai báo rollback strategy phù hợp với loại hệ thống:

- Rollback code/artifact hoặc redeploy phiên bản trước.
- Database migration có backward-compatible/expand-contract strategy khi cần.
- Feature flag/traffic rollback nếu dự án hỗ trợ.
- Backup/restore chỉ được thực hiện theo quy trình đã kiểm thử và có approval phù hợp.
- Người chịu trách nhiệm, điều kiện kích hoạt rollback và thông báo incident.

Không giả định mọi database migration đều có thể rollback tự động. Nếu migration phá hủy hoặc không tương thích ngược, phải có approval riêng, backup/restore plan và maintenance/rollout strategy. Khi production smoke test thất bại, phải mở incident, dừng các promotion tiếp theo và kích hoạt rollback/escalation theo policy.

## 41.6. Bảo vệ `main`

- Cấm Worker push trực tiếp hoặc force-push vào `main`.
- Cấm bypass required checks và approval gate.
- Chỉ Release/Promotion service hoặc actor được ủy quyền mới có quyền tích hợp/deploy production.
- Bắt buộc audit trail cho mọi thay đổi protection, approval, merge và deployment.
- Hotfix production phải có workflow riêng, sau đó đồng bộ lại `dev` để tránh drift.

---

# 42. Model/Runtime Allocation — Hướng dẫn động, không hardcode

Framework Core chỉ định nghĩa capability-based routing contract. Việc chọn model/runtime cụ thể thuộc Project Profile hoặc runtime configuration.

Leader khi lập kế hoạch phải đề xuất role/capability và model/runtime phù hợp theo:

- Loại task: discovery, planning, implementation, debugging, review, QA triage, documentation, security hoặc integration.
- Độ phức tạp, mức rủi ro và phạm vi ảnh hưởng.
- Khả năng sử dụng tool/CLI, repository context và output format.
- Chất lượng thực tế, latency, quota, giá và ngân sách.
- Tính độc lập giữa Coder và Reviewer.
- Model/runtime availability và ID chính xác được cấu hình trong môi trường.

Mỗi route cần khai báo hoặc resolve được: role/capability → runtime adapter → executable/provider → exact model ID → permissions/tools → context policy → resource/budget limits → fallback/escalation.

Không hardcode các tên model, model version, endpoint hoặc giá vào Core. Không giả định tên hiển thị trong giao diện chính là model ID dùng trong API. Phải kiểm tra model ID/runtime thực tế trước khi bật route. Nếu model không tồn tại, không có quota hoặc không hỗ trợ tool cần thiết, route phải báo `BLOCKED`/fallback theo policy chứ không âm thầm chọn model khác.

Có thể dùng model chi phí thấp cho task rõ ràng, ít rủi ro; chuyển sang model mạnh hơn khi task phức tạp, review khó, debug xuyên module hoặc security/architecture risk cao. Không hạ cấp reviewer độc lập hay bỏ QA để tiết kiệm chi phí. Ghi nhận token/cost nếu provider cung cấp; không khẳng định số liệu khi không có telemetry.

---

# 43. Bổ sung Acceptance Criteria cho Git, Staging và Production Delivery

Các checklist này bổ sung cho Mục 22 và Mục 31:

## 43.1. Git và Merge Queue

- [ ] Worker có thể commit/push task branch được cấp theo policy.
- [ ] Worker không thể push trực tiếp vào `dev`, `main` hoặc branch được bảo vệ.
- [ ] Worker không thể tự merge hoặc bypass Merge Queue.
- [ ] Task/branch/worktree/base SHA/commit SHA được liên kết và truy vết.
- [ ] Conflict được phân loại và xử lý trong branch/worktree cô lập.
- [ ] Worker chỉ tự xử lý conflict textual/generated trong phạm vi an toàn; conflict contract/database/business/architecture được escalation.
- [ ] Integration candidate được kiểm tra trên `dev` mới nhất.
- [ ] Candidate được tạo lại/retest nếu base SHA thay đổi làm mất hiệu lực evidence.
- [ ] Chỉ Merge Queue/Integration service có quyền merge vào `dev`.
- [ ] Không có force-push hoặc rewrite history trái phép.

## 43.2. Staging và Owner Acceptance

- [ ] `dev` được deploy vào staging/review environment theo Project Profile.
- [ ] Deployment record có commit SHA, service, environment, deployment ID và URL.
- [ ] Smoke/API/E2E test sau deploy được liên kết với đúng deployment và SHA.
- [ ] Final regression và security gates bắt buộc đã Pass trước khi yêu cầu Owner acceptance.
- [ ] Owner nhận được URL, summary, known issues và evidence.
- [ ] Feedback được chuyển thành task/Change Request có acceptance criteria.
- [ ] Project không được đánh dấu hoàn tất chỉ vì mọi task đã merge.

## 43.3. Production Promotion

- [ ] `main` được bảo vệ và không nhận push trực tiếp từ Worker.
- [ ] Promotion Candidate xác định chính xác SHA đã được staging test và Owner chấp thuận.
- [ ] Nếu `dev` tiến lên sau approval, không tự động promote HEAD mới; candidate phải giữ nguyên hoặc được kiểm thử/duyệt lại.
- [ ] Có approval record gắn với candidate SHA và environment đích.
- [ ] Production deployment truy vết được đến source SHA và artifact.
- [ ] Có production smoke test và observation window.
- [ ] Có rollback/incident plan phù hợp, đặc biệt với database migration.
- [ ] Hotfix production có quy trình đồng bộ trở lại `dev`.

---

# 44. Roadmap ưu tiên bổ sung cho V4

Không triển khai tất cả hạng mục cùng lúc. Đưa vào roadmap dựa trên audit và dependency thực tế.

## P0 — Trước khi cho phép tự động tích hợp và staging review

1. Branch permission matrix: Worker task branch push; cấm direct push/merge vào `dev` và `main`.
2. Task ↔ branch ↔ worktree ↔ base SHA ↔ commit SHA mapping.
3. Merge Queue duy nhất cho mỗi integration branch.
4. Candidate validation trên base mới nhất.
5. Conflict classification, isolated remediation và escalation policy.
6. Review/QA evidence gắn với commit.
7. Deployment provenance và staging smoke test.
8. Project Owner acceptance record cho Feature/Milestone/Project.

## P0 — Trước khi production promotion

1. Protected `main` và quyền promotion tách biệt khỏi Worker.
2. Immutable Promotion Candidate gắn SHA.
3. Staging evidence và Owner approval gắn đúng SHA.
4. Quy trình release/deploy có audit trail.
5. Production smoke test và rollback/incident plan.
6. Database migration compatibility/backup strategy khi áp dụng.

## P1 — Tăng độ ổn định và hiệu quả

1. Tự động change impact analysis và test selection.
2. Merge Queue metrics và conflict analytics.
3. Deployment concurrency control và stale deployment cancellation.
4. Release dashboard và human acceptance summary.
5. Model routing telemetry, token/cost budget và escalation analytics.
6. Automated rollback recommendation; hành động rollback vẫn theo approval policy.

## P2 — Mở rộng theo nhu cầu

1. Progressive delivery/canary/blue-green nếu nền tảng hỗ trợ.
2. Multi-environment promotion và release train.
3. SLO/error budget và production observability nâng cao.
4. Multi-project release governance.

---

# 45. Chỉ dẫn bổ sung cho Agent triển khai V4

1. Kế thừa toàn bộ yêu cầu V3; không loại bỏ các yêu cầu Core, Monorepo, Project Profile, Orca orchestration, Superpowers policy, Playwright, QA, context, recovery, security và observability.
2. Xem các Mục 38–44 là phần làm rõ/bổ sung có hiệu lực cho Git permissions, conflict resolution, staging acceptance và production promotion.
3. Khi có câu chữ cũ chưa rõ về quyền push, hiểu theo nguyên tắc: Worker được push task branch riêng; không được push trực tiếp vào nhánh tích hợp hoặc production.
4. Khi có conflict, không mặc định giao Worker tự merge. Worker có thể sửa branch của mình trong phạm vi an toàn; Integration Agent xử lý candidate trong worktree riêng; conflict ngữ nghĩa phải escalation.
5. Không cho Worker merge vào `dev` hoặc `main`; Merge Queue quản lý `dev`, Promotion Workflow quản lý `main`.
6. Không mặc định deploy provider. Vercel/Railway chỉ là ví dụ có thể khai báo trong Project Profile.
7. Không mặc định promote HEAD mới nhất của `dev`; phải promote đúng SHA đã được test và chấp thuận.
8. Không bỏ qua Owner acceptance chỉ vì CI pass hoặc deployment thành công.
9. Không tuyên bố Git permission, deployment, rollback, 24/7 hoặc model routing đã được triển khai nếu chưa có code/config/runtime evidence và test tương ứng.
10. Trong audit, phải xác định rõ phần nào là policy/documentation, phần nào đã enforce bằng Git provider, Orca, adapter, CI/CD hoặc deployment provider.
11. Nếu Orca hiện tại không hỗ trợ một hành vi yêu cầu, phải ghi `MISSING`/`PARTIAL`, đề xuất adapter hoặc giải pháp khả thi; không bịa command/API hoặc giả định tính năng tồn tại.
12. Triển khai theo phase nhỏ, có baseline, migration, tests, independent review và rollback; không rewrite toàn bộ repository chỉ để khớp cây thư mục mẫu.

**Nguyên tắc delivery cuối cùng của V4:** Agent Team được tự động hóa từ task branch đến tích hợp `dev`, staging deployment, automated QA và báo cáo nghiệm thu. Project Owner tập trung đánh giá sản phẩm qua môi trường staging và phê duyệt release. Chỉ đúng commit SHA đã được kiểm thử và chấp thuận mới được promote lên `main`. Worker có quyền hoàn thành và push công việc của mình, nhưng không có quyền tự merge vào nhánh tích hợp hoặc production. Orca giữ quyền điều phối duy nhất trong Run; mọi hành động phải có permission enforcement, evidence và audit trail tương ứng.
