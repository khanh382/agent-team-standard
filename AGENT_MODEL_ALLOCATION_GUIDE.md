# AGENT MODEL ALLOCATION GUIDE

## Hướng dẫn gợi ý phân bổ Agent, Runtime và Model theo từng dự án

**Phiên bản:** 2.0  
**Ngày đối chiếu model/giá:** 02-12-2026  
**Mục đích:** Tài liệu tham khảo độc lập để Claude Code Leader phân tích và đề xuất cơ cấu Agent/Model phù hợp cho từng dự án.  
**Phạm vi:** Claude Code + DeepSeek Flash thông qua OpenCode; Orca là Execution Orchestrator duy nhất trong profile `ORCA_MANAGED`.

> **Đây là tài liệu gợi ý bên ngoài Framework Core.** Không tự động thêm file này vào cấu trúc chuẩn, không xem các phân công bên dưới là luật cứng và không được sửa Framework Core chỉ vì một gợi ý trong tài liệu này. Leader phải đọc Project Profile, yêu cầu thực tế, năng lực runtime đang được cấu hình và ngân sách của dự án trước khi đề xuất.

---

# 1. Tóm tắt quyết định khuyến nghị

Mô hình mặc định ưu tiên cân bằng **năng lực thực thi, chất lượng đầu ra và chi phí**:

| Thành phần | Runtime | Model khuyến nghị | Trách nhiệm chính |
|---|---|---|---|
| Project Leader / Planning Authority | Claude Code | **Claude Opus 5.5** | Phân tích yêu cầu, thiết kế giải pháp, lập kế hoạch, quyết định kiến trúc và xử lý escalation |
| Execution Orchestrator | Orca | **Không cần LLM cho orchestration cốt lõi** | Điều phối bằng state machine, queue, dependency, policy, timeout, retry, checkpoint và merge queue |
| Orca text helper (khi thật sự cần) | OpenCode | **DeepSeek Flash** | Phân loại yêu cầu đơn giản, tóm tắt trạng thái, chuẩn hóa báo cáo ngắn |
| Worker mặc định | OpenCode | **DeepSeek Flash** | Thực hiện task có phạm vi rõ, độ phức tạp thấp/trung bình, có contract và test rõ |
| Worker nâng cao | Claude Code | **Claude Sonnet 5.5** | Task nhiều file, logic nghiệp vụ khó, tích hợp phức tạp, refactor có rủi ro vừa/cao |
| Independent Code Reviewer | Claude Code | **Claude Sonnet 5.5** | Review độc lập dựa trên diff, contract, acceptance criteria và test evidence |
| Principal Reviewer / Security Reviewer | Claude Code | **Claude Opus 5.5** | Review thay đổi có rủi ro cao, authorization, payment, multi-tenant, security boundary, kiến trúc |
| Deep reasoning escalation | Claude Code | **Claude Fable 5.2** | Chỉ dùng khi Opus ở effort cao vẫn không giải quyết được bài toán khó hoặc agentic dài hạn đặc biệt |
| QA execution | CI/scripts/test runner | **Không cần LLM cho test deterministic** | Chạy lint, typecheck, unit, integration, E2E, security scanners và regression |
| QA triage / log summarizer | OpenCode | **DeepSeek Flash** | Phân loại lỗi, gom nhóm log, tóm tắt test failure và evidence |
| UX/UI Specialist | Claude Code hoặc OpenCode | **Sonnet 5.5 mặc định; Flash cho task UI nhỏ** | Thiết kế luồng, component, accessibility, responsive, design consistency |
| Documentation / Changelog | OpenCode | **DeepSeek Flash** | Tài liệu kỹ thuật, release notes, handoff, changelog theo dữ liệu đã xác minh |

## Kết luận phân bổ

- **Opus 5.5:** bộ não chiến lược của Leader và chuyên gia xử lý quyết định quan trọng.
- **Sonnet 5.5:** tầng chuyên môn chất lượng cao, dùng cho task khó hơn khả năng an toàn của Flash và review độc lập.
- **DeepSeek Flash:** lực lượng thực thi mặc định cho các task rõ ràng, có giới hạn và có thể kiểm chứng; tối ưu chi phí khi số lượng task lớn.
- **Fable 5.2:** tầng chuyên gia đặc biệt, không phải model chạy thường trực.
- **Orca:** ưu tiên deterministic orchestration, không dùng LLM để làm những việc phần mềm có thể xử lý chính xác.

---

# 2. Phân biệt Runtime, Agent, Role và Model

Không được xem các khái niệm sau là một:

- **Role:** trách nhiệm nghiệp vụ/kỹ thuật, ví dụ Backend Developer, Reviewer, QA Analyst.
- **Agent:** một phiên làm việc được giao một Role cùng Task Contract, context, quyền hạn và phạm vi cụ thể.
- **Runtime:** công cụ thực thi Agent, trong cấu hình này chủ yếu là Claude Code hoặc OpenCode.
- **Model:** mô hình được Runtime gọi để suy luận và tạo đầu ra.
- **Orchestrator:** thành phần quản lý lifecycle và phân phối nhiệm vụ. Trong profile `ORCA_MANAGED`, Orca là orchestrator duy nhất.

Ánh xạ phải được cấu hình và xác minh theo chuỗi:

`role → capability → runtime → adapter/provider → model ID → permission set → worktree → task contract`

Một tên model được ghi trong Markdown **không đồng nghĩa** model đó đã được cài đặt, xác thực API key, bật quyền tool calling hoặc hoạt động với Runtime.

## 2.1 Runtime mặc định

| Runtime | Dùng cho | Không được mặc định giao |
|---|---|---|
| Claude Code | Leader, kiến trúc, worker nâng cao, reviewer độc lập, security review | Điều phối lifecycle thay Orca trong cùng một Run |
| OpenCode + DeepSeek provider | Worker tiết kiệm chi phí, QA triage, documentation, các task có contract rõ | Quyết định kiến trúc toàn dự án hoặc tự ý thay đổi scope |
| Orca | Dispatch, dependency, queue, retry, timeout, checkpoint, QA gate, merge queue, báo cáo | Tự suy diễn và thay đổi yêu cầu/kiến trúc khi chưa được Leader phê duyệt |

**Nguyên tắc:** Một Run chỉ có một Execution Orchestrator có thẩm quyền. Claude Code Leader lập kế hoạch và ra quyết định; Orca điều phối thực thi. Worker không tự mở một luồng orchestration cạnh tranh.

---

# 3. Model Registry tham khảo

Model ID dưới đây là tên model/API ID được đối chiếu theo tài liệu nhà cung cấp tại ngày ghi trên đầu tài liệu. Cần kiểm tra lại model có xuất hiện trong phiên bản Runtime và tài khoản đang dùng hay không trước khi triển khai.

| Nhà cung cấp | Tên model | API model ID | Dùng trong cấu hình này |
|---|---|---|---|
| DeepSeek | DeepSeek V4.1 Flash 1017 | `deepseek-flash` | OpenCode Worker mặc định |
| Anthropic | Claude Sonnet 5.5 | `claude-sonnet-5-5` | Worker nâng cao, Reviewer, UX/UI |
| Anthropic | Claude Opus 5.5 | `claude-opus-5-5` | Leader, Principal Reviewer, Security |
| Anthropic | Claude Fable 5.2 | `claude-fable-5-2` | Escalation đặc biệt |
| Anthropic | Claude Haiku 5.5 | `claude-haiku-5-5` | Tùy chọn cho phân loại/tóm tắt khối lượng lớn nếu đã có quyền truy cập; không bắt buộc trong baseline |

### Ghi chú quan trọng về OpenCode

- DeepSeek API model name hiện tại là `deepseek-flash`.
- Trong OpenCode, chọn provider DeepSeek và chọn model trong danh sách `/models`. ID hiển thị trong catalog thường có dạng `deepseek/<model-id>`, nhưng **không được tự đoán hoặc hardcode nếu catalog của bản OpenCode đang dùng hiển thị khác**.
- Với OpenCode, nên xác minh bằng `/models`, chọn chính xác model được provider DeepSeek cung cấp, sau đó lưu model reference đã xác minh vào Project Profile/Model Registry.
- Không dùng model alias cũ nếu nhà cung cấp đã retire hoặc chuyển hướng alias mà không kiểm tra lại.

### Ghi chú về Claude Code

- Dùng Claude Code làm Runtime cho các Role thuộc nhóm Claude.
- Model ID/API alias và tên lựa chọn hiển thị trong Claude Code có thể khác cách một provider khác đặt tên. Leader/Orca phải dùng model identifier mà phiên bản Claude Code đang hỗ trợ, không tự tạo lệnh hoặc cấu hình khi chưa kiểm chứng.
- Nếu đang dùng gói Claude Code theo subscription, mức tiêu thụ/giới hạn thực tế chịu chính sách gói và giới hạn sử dụng tương ứng; giá API theo token ở phần 9 **không tự động là hóa đơn của subscription**.

---

# 4. Bảng phân công Model chi tiết theo Role và loại Task

Bảng này là điểm xuất phát. Leader phải điều chỉnh dựa trên stack, domain, rủi ro, độ mới của yêu cầu, mức độ độc lập và khả năng kiểm thử.

| Role | Loại nhiệm vụ | Model mặc định | Runtime | Escalation | Ghi chú giao việc |
|---|---|---|---|---|---|
| Product/Business Analyst | Trích xuất yêu cầu, chuẩn hóa user stories, acceptance criteria từ mô tả rõ | DeepSeek Flash | OpenCode | Sonnet 5.5 | Leader phê duyệt baseline và xử lý mâu thuẫn nghiệp vụ |
| Product/Business Analyst | Yêu cầu mơ hồ, xung đột nhiều stakeholder, ảnh hưởng scope lớn | Sonnet 5.5 | Claude Code | Opus 5.5 | Không tự quyết định thay Product Owner |
| Project Leader | Phân tích dự án, chia milestone/epic/task, dependency DAG | Opus 5.5 | Claude Code | Fable 5.2 | Chỉ hoạt động ở planning/decision gates, không poll liên tục |
| Solution Architect | Phác thảo module, API contract, lựa chọn kỹ thuật thông thường | Sonnet 5.5 | Claude Code | Opus 5.5 | Có thể để Flash thu thập thông tin/soạn nháp trước |
| Solution Architect | Quyết định kiến trúc lớn, distributed workflow, multi-tenant, consistency, migration rủi ro | Opus 5.5 | Claude Code | Fable 5.2 | Yêu cầu nêu trade-off, failure modes và phương án rollback |
| Tech Lead / Task Planner | Chuyển feature thành task kỹ thuật theo module với contract rõ | Sonnet 5.5 | Claude Code | Opus 5.5 | Orca chỉ dispatch sau khi task đủ điều kiện |
| Backend Developer | CRUD, DTO, validation, controller/service đơn giản, endpoint theo contract | DeepSeek Flash | OpenCode | Sonnet 5.5 | Phải có file scope, test expectation và API contract |
| Backend Developer | Business logic phức tạp, nhiều module, transaction, concurrency, idempotency | Sonnet 5.5 | Claude Code | Opus 5.5 | Không giao Flash tự thiết kế lại domain/architecture |
| Frontend Developer | Form, table, filter, CRUD screen, component nhỏ theo design system | DeepSeek Flash | OpenCode | Sonnet 5.5 | Cấp screenshot/spec/component reference có liên quan |
| Frontend Developer | State management phức tạp, routing, optimistic update, complex interaction | Sonnet 5.5 | Claude Code | Opus 5.5 | Kiểm tra loading/empty/error/success/responsive states |
| Database Developer | Migration đơn giản, index rõ ràng, query theo schema/contract | DeepSeek Flash | OpenCode | Sonnet 5.5 | Không được tự ý đổi schema contract ngoài task |
| Database Architect | Data model, partitioning, locking, migration nhiều hệ thống, query plan quan trọng | Opus 5.5 | Claude Code | Fable 5.2 | Cần kiểm tra dữ liệu, rollback và backward compatibility |
| API / Integration Developer | Adapter, webhook handler, mapping payload có spec rõ | DeepSeek Flash | OpenCode | Sonnet 5.5 | Bắt buộc kiểm tra signature, idempotency, retry và timeout theo yêu cầu |
| API / Integration Developer | Tích hợp nhiều bên, auth flow, consistency giữa hệ thống | Sonnet 5.5 | Claude Code | Opus 5.5 | Nêu rõ trust boundary và failure handling |
| Bug Fixer | Bug tái hiện được, stack trace rõ, phạm vi hẹp | DeepSeek Flash | OpenCode | Sonnet 5.5 | Sửa nhỏ nhất có thể; thêm regression test |
| Bug Fixer | Lỗi khó tái hiện, race condition, regression liên module | Sonnet 5.5 | Claude Code | Opus 5.5 | Dùng evidence, không đoán mò và không sửa lan rộng |
| Refactoring Agent | Refactor cục bộ, semantics được giữ nguyên và có test | DeepSeek Flash | OpenCode | Sonnet 5.5 | Tránh kết hợp refactor và thay đổi business behavior |
| Refactoring Agent | Refactor kiến trúc, boundary hoặc public contract | Sonnet 5.5 | Claude Code | Opus 5.5 | Phải có migration plan và compatibility checks |
| UX/UI Specialist | Chỉnh layout, component, CSS, responsive theo design rõ | DeepSeek Flash | OpenCode | Sonnet 5.5 | Dùng Flash khi task nhỏ và có visual reference rõ |
| UX/UI Specialist | Design system, user journey, accessibility, interaction phức tạp | Sonnet 5.5 | Claude Code | Opus 5.5 | Leader/Product Owner phê duyệt thay đổi ảnh hưởng sản phẩm |
| Code Reviewer | Review thông thường, diff theo task contract | Sonnet 5.5 | Claude Code | Opus 5.5 | Phải độc lập với tác giả; không chỉ tóm tắt diff |
| Code Reviewer | Thay đổi kiến trúc, dữ liệu quan trọng, auth/payment/permission | Opus 5.5 | Claude Code | Fable 5.2 khi thực sự cần | Ưu tiên defect/risk, không yêu cầu Opus review mọi thay đổi nhỏ |
| Security Reviewer | Kiểm tra lỗi phổ biến theo checklist, phân loại scanner output | DeepSeek Flash | OpenCode | Sonnet 5.5 | Chỉ là pre-review; không thay thế security gate |
| Security Reviewer | AuthN/AuthZ, tenant isolation, payment, secret, PII, SSRF, injection, privilege escalation | Opus 5.5 | Claude Code | Fable 5.2 / human security review | Không được để Flash là reviewer duy nhất với thay đổi critical |
| QA/Test Analyst | Sinh test case từ acceptance criteria rõ | DeepSeek Flash | OpenCode | Sonnet 5.5 | Test phải trace về requirement |
| QA/Test Analyst | Test strategy, E2E flows phức tạp, test data và risk-based coverage | Sonnet 5.5 | Claude Code | Opus 5.5 | Không để model tự tuyên bố PASS thay test runner |
| QA Triage | Gom nhóm lỗi, tóm tắt log, map lỗi với task | DeepSeek Flash | OpenCode | Sonnet 5.5 | Dữ liệu log cần lọc, redaction và giới hạn kích thước |
| QA Execution | Unit/integration/E2E/lint/typecheck/build | CI/Test Runner | Không LLM | Worker chỉ phân tích lỗi nếu fail | Test deterministically, lưu raw report và compact summary |
| DevOps / CI | Viết pipeline đơn giản theo template và spec rõ | DeepSeek Flash | OpenCode | Sonnet 5.5 | Không cấp production secret; dùng env references |
| DevOps / Infrastructure | Thiết kế deployment, networking, security boundary, rollback | Sonnet 5.5 | Claude Code | Opus 5.5 | Production change cần approval và runbook |
| Documentation | README, changelog, API docs từ nguồn đã xác minh | DeepSeek Flash | OpenCode | Sonnet 5.5 | Không bịa behavior hoặc endpoint chưa triển khai |
| Research / Technical Analyst | Tóm tắt tài liệu có nguồn và so sánh tiêu chí rõ | DeepSeek Flash | OpenCode | Sonnet 5.5 | Model phải ghi nguồn, thời điểm và độ chắc chắn |
| Research / Technical Analyst | Đánh giá công nghệ có ảnh hưởng kiến trúc dài hạn | Sonnet 5.5 | Claude Code | Opus 5.5 | Leader quyết định lựa chọn cuối cùng |
| Release / Handoff Writer | Tổng hợp trạng thái, evidence, release note | DeepSeek Flash | OpenCode | Sonnet 5.5 | Chỉ tổng hợp dữ kiện có sẵn, không tự duyệt release |

---

# 5. Ma trận chọn Model theo độ khó, rủi ro và khả năng kiểm chứng

Không chọn model chỉ dựa trên số file hoặc số dòng code. Phân loại task theo các chiều sau:

| Tiêu chí | Low | Medium | High / Critical |
|---|---|---|---|
| Scope | Một file hoặc một component | Nhiều file trong một module | Nhiều module hoặc public contract |
| Business logic | CRUD/logic hiển nhiên | Rule nhiều nhánh | Tiền, quyền, trạng thái quan trọng, consistency |
| Ambiguity | Contract rõ | Một vài điểm chưa rõ | Mâu thuẫn yêu cầu hoặc thiếu dữ kiện trọng yếu |
| Reversibility | Dễ rollback | Rollback có điều kiện | Khó rollback/data migration/production impact |
| Security impact | Không xử lý dữ liệu nhạy cảm | Có auth/data access | AuthZ, tenant isolation, payment, secrets, PII |
| Verification | Test deterministic rõ | Test cần chuẩn bị thêm | Oracle khó, thiếu test, ảnh hưởng production |

## 5.1 Luật định tuyến mặc định

1. **DeepSeek Flash:** Low và Medium khi Task Contract rõ, phạm vi được giới hạn, có test hoặc cách xác minh khách quan.
2. **Claude Sonnet 5.5:** Medium phức tạp hoặc High nhưng có thể chia nhỏ; thay đổi đa file/liên module; task cần reasoning và chất lượng code cao hơn.
3. **Claude Opus 5.5:** High/Critical, kiến trúc, quyết định rủi ro, debug phức tạp, security review và các trường hợp Sonnet/Flash không đạt.
4. **Claude Fable 5.2:** Chỉ escalation sau khi đã có evidence cho thấy Opus 5.5 với effort cao vẫn không đủ; không mặc định giao task cho Fable.
5. **Haiku 5.5:** Tùy chọn nếu đã có sẵn trong Claude Code và kinh tế hơn cho classification/extraction; không cần thêm chỉ để thay DeepSeek Flash trong baseline này.

## 5.2 Quy tắc không được hạ cấp tùy tiện

Không chuyển task Critical từ Opus/Sonnet xuống Flash chỉ vì tiết kiệm chi phí nếu việc đó làm mất:

- Independent review;
- Security review cần thiết;
- Test coverage bắt buộc;
- Kiểm tra dữ liệu/migration/rollback;
- Human approval theo policy.

Có thể dùng Flash để thu thập, rà soát sơ bộ hoặc tạo bản nháp, nhưng người/model có trách nhiệm phê duyệt cuối cùng phải phù hợp với rủi ro.

---

# 6. Model Routing và Escalation Policy

## 6.1 Luồng mặc định

`Task Contract → Risk/Complexity Classification → Model Route → Execution → Deterministic Verification → Review → Accept / Revise / Escalate`

Không giao cùng một task đồng thời cho hai model cùng sửa một worktree. Nếu cần so sánh hai cách tiếp cận, hãy dùng worktree tách biệt và chỉ làm khi giá trị so sánh lớn hơn chi phí.

## 6.2 Điều kiện escalation

| Tình huống | Hành động |
|---|---|
| Task thiếu thông tin hoặc acceptance criteria không rõ | Trả về Leader/Owner để làm rõ; không nâng model để đoán requirement |
| Flash không hiểu codebase hoặc cần thay đổi nhiều boundary | Yêu cầu Worker tạo compact evidence, sau đó chuyển Sonnet |
| Flash thất bại 2 vòng sửa có evidence | Sonnet phân tích nguyên nhân; không retry vô hạn |
| Sonnet thất bại hoặc phát hiện rủi ro kiến trúc | Chuyển Opus hoặc Leader quyết định |
| Thay đổi Critical | Opus review hoặc review chuyên trách theo policy ngay cả khi code do Flash tạo |
| Opus ở effort cao vẫn không giải quyết được bài toán thực sự khó | Leader cân nhắc Fable 5.2 hoặc human specialist |
| Lỗi do môi trường, secret, dependency hoặc flaky test | Xử lý nguyên nhân môi trường; không tự động nâng model |

**Lưu ý:** “Hai vòng” là ngưỡng khởi đầu có thể cấu hình, không phải luật cứng. Trước khi escalation, Orca cần phân loại lỗi: code defect, test defect, environment, dependency, data fixture, permission hay requirement gap.

## 6.3 Điều kiện kết thúc escalation

Một task chỉ được coi là hoàn tất khi:

- Acceptance criteria được đáp ứng;
- Test/verification cần thiết đã chạy;
- Reviewer độc lập chấp nhận hoặc ghi rõ ngoại lệ được phê duyệt;
- Không còn blocker chưa xử lý;
- Evidence và trạng thái được lưu;
- Không để task tiếp tục gọi model lặp vô hạn.

---

# 7. Thiết kế Context và Token Optimization cho từng Role

Mục tiêu không phải ép model dùng ít Token bằng mọi giá. Mục tiêu là **không gửi dữ liệu dư thừa, không đọc lại vô ích và không buộc model tái khám phá thông tin đã có**, trong khi vẫn duy trì tính đúng đắn.

## 7.1 Context hierarchy

| Tầng context | Nội dung | Ai cần đọc |
|---|---|---|
| Framework Core | Governance, policy, role contract, workflow chung | Leader/Orca; Worker chỉ nhận rule cần thiết |
| Project Profile | Domain, stack, architecture, repo map, conventions, shared contracts | Leader; Worker theo module/task |
| Milestone/Epic | Mục tiêu, dependency, architecture decision liên quan, acceptance criteria | Leader và Agent liên quan |
| Task Package | Scope, files/modules, contract, constraints, test commands, definition of done | Worker/Reviewer được giao |
| Execution Evidence | Diff, test summary, log excerpt, screenshots chọn lọc, artifacts | Reviewer/QA/Leader theo nhu cầu |

## 7.2 Task Context Package bắt buộc

Orca nên tạo gói context tối thiểu nhưng đủ dùng cho mỗi task:

```yaml
task_id: "TASK-XXX"
project_id: "PROJECT-XXX"
role: "backend_developer"
runtime: "opencode"
model_policy: "economy_first_with_escalation"
objective: "Mô tả kết quả cần đạt"
source_of_truth:
  - "docs/contracts/related-contract.md"
  - "path/to/relevant/module"
scope:
  include:
    - "path/to/file-a"
  exclude:
    - "unrelated-module"
constraints:
  - "Không thay đổi public API ngoài contract"
acceptance_criteria:
  - "Tiêu chí có thể xác minh"
test_commands:
  - "lệnh test liên quan"
dependencies:
  - "TASK-YYY"
required_evidence:
  - "git diff summary"
  - "test result summary"
```

Chỉ đưa file/context cần thiết. Không đính kèm toàn bộ repo, toàn bộ lịch sử chat hay toàn bộ tài liệu framework cho mỗi task.

## 7.3 Quy tắc đọc dữ liệu

- Đọc chỉ mục dự án trước, mở đúng tài liệu hoặc code liên quan sau.
- Dùng Git diff, changed-file list, symbol search và dependency map để giới hạn phạm vi.
- Có thể tái sử dụng context khi hash/version còn đúng và nội dung chưa thay đổi.
- Phải đọc lại khi file đã đổi, contract đổi, evidence stale, task chuyển owner, context bị compact mất chi tiết quan trọng hoặc có nghi vấn về tính đúng đắn.
- Không áp dụng “read once tuyệt đối”; xác minh lại là cần thiết khi có thay đổi hoặc rủi ro.
- Không in toàn bộ log, lockfile, generated files, vendored code hoặc output build nếu không liên quan.
- Worker trả về summary có cấu trúc và link/path đến evidence; không paste lại nguyên tài liệu đã được Leader/Orca biết.

## 7.4 Context boundary theo vai trò

| Role | Nên nhận | Không nên nhận mặc định |
|---|---|---|
| Leader | Owner request, Project Profile, ADR liên quan, milestone status, proposal/evidence tóm tắt | Toàn bộ raw logs và mọi file source |
| Orca | Task graph, status, dependencies, policy, permissions, worker summary, evidence references | Full source code và toàn bộ lịch sử suy luận của worker |
| Worker | Task Contract, module map, related files/contracts, test commands | Tất cả tài liệu dự án không liên quan |
| Reviewer | Acceptance criteria, relevant ADR/contract, diff, test evidence, security checklist | Toàn bộ conversation của coder nếu không cần thiết |
| QA | Acceptance criteria, environment, test data, runbook, test result | Source tree toàn bộ nếu chỉ cần chạy test |
| Documentation | Facts đã xác nhận, public interfaces, changelog evidence | Suy diễn behavior từ code chưa kiểm chứng |

## 7.5 Handoff và checkpoint

Mỗi Agent bàn giao theo cấu trúc:

```yaml
status: "completed | blocked | needs_review"
summary: "Tối đa vài đoạn ngắn"
changed_files:
  - "path/to/file"
key_decisions:
  - "Quyết định và lý do ngắn gọn"
commands_run:
  - "command"
test_results:
  passed: []
  failed: []
known_risks: []
blockers: []
next_action: "Hành động đề xuất"
evidence_refs:
  - "artifact/test-report/path-or-id"
```

Không yêu cầu Worker gửi toàn bộ chain-of-thought hoặc bản ghi suy luận riêng tư. Chỉ cần quyết định, căn cứ kỹ thuật có thể kiểm chứng, thay đổi, test, rủi ro và evidence.

---

# 8. Cơ chế kiểm tra chất lượng để bảo vệ chi phí

## 8.1 Ưu tiên công cụ deterministic

Các việc sau không cần gọi LLM nếu script/tool có thể trả lời chính xác:

- Format/lint;
- Typecheck;
- Unit/integration/E2E test;
- Build;
- Dependency audit;
- Static analysis;
- Grep/search chính xác;
- Kiểm tra diff, file list, branch, status;
- Schema validation;
- Kiểm tra convention tự động.

LLM được dùng để phân tích nguyên nhân và đề xuất cách sửa khi deterministic check thất bại.

## 8.2 Review độc lập

- Người/model review không nên là chính Agent đã viết task.
- Review theo diff và requirement, không đọc lại repo hoàn toàn nếu diff/context đủ.
- Review phải liệt kê findings theo severity, file/line, tác động và cách tái hiện.
- DeepSeek Flash có thể làm pre-review, nhưng không thay thế Sonnet/Opus cho review rủi ro cao theo policy.

## 8.3 Không tiết kiệm Token bằng cách giảm chất lượng

Không được bỏ test, review, security check, migration validation hoặc regression chỉ vì muốn giảm chi phí model. Tiết kiệm bằng context đúng, route model hợp lý, giảm retry và dùng công cụ deterministic.

---

# 9. Chi phí tham khảo và chiến lược tối ưu ngân sách

**Đơn vị:** USD cho 1 triệu Token (MTok). Giá API tham khảo tại 02-12-2026, không bao gồm thuế, phụ phí hoặc khác biệt về plan/region. Giá có thể thay đổi; kiểm tra trang giá chính thức trước khi lập ngân sách.

| Model | Input cache miss / base | Input cache hit | Output | Vai trò khuyến nghị |
|---|---:|---:|---:|---|
| DeepSeek Flash – off-peak | $0.15 | $0.003 | $0.60 | Worker mặc định, triage, docs |
| DeepSeek Flash – peak | $0.30 | $0.006 | $1.20 | Cùng model, giá giờ cao điểm |
| Claude Haiku 5.5 (prompt ≤100K) | $0.10 | $0.01 | $0.50 | Tùy chọn classification/extraction |
| Claude Sonnet 5.5 | $2.00 | $0.10 | $10.00 | Worker nâng cao, review |
| Claude Opus 5.5 | $4.00 | $0.20 | $20.00 | Leader, security, critical review |
| Claude Fable 5.2 | $8.00 | $0.20 | $40.00 | Escalation đặc biệt |

### 9.1 Cách đọc giá

- DeepSeek Flash có giá khác nhau theo giờ peak/off-peak. Theo lịch hiện hành của DeepSeek, peak là 01:00–04:00 UTC và 06:00–10:00 UTC, thứ Hai đến thứ Sáu, trừ ngày nghỉ lễ Trung Quốc. Quy đổi giờ Việt Nam (UTC+7): khoảng **08:00–11:00 và 13:00–17:00** các ngày làm việc; cần kiểm tra lịch nghỉ lễ và thông báo mới nhất của nhà cung cấp.
- DeepSeek cache hit giảm mạnh chi phí input, nhưng không phải Token miễn phí và vẫn chiếm context window.
- Giá Claude ở bảng là giá API theo Token. Nếu dùng Claude Code qua subscription hoặc gói có usage allowance, chi phí thực tế được điều chỉnh theo điều kiện gói đó, không lấy bảng API làm hóa đơn trực tiếp.
- Chi phí thực tế phụ thuộc input/output, prompt cache, thinking/reasoning, số lượt tool call, số lần retry, thời lượng context và cơ chế billing của provider/runtime.

### 9.2 Chính sách ngân sách

1. Route Flash trước cho task Low/Medium rõ ràng.
2. Chỉ dùng Sonnet/Opus khi risk, complexity hoặc evidence yêu cầu.
3. Fable phải có lý do escalation rõ ràng và được giới hạn số lần gọi.
4. Không cho Agent lặp vô hạn; thiết lập max attempts, timeout, token/cost budget và stop condition.
5. Theo dõi chi phí theo `project_id`, `run_id`, `task_id`, `agent_role`, `runtime`, `model_id`.
6. So sánh **cost per accepted task** thay vì chỉ so giá input token.
7. Không chuyển một task sang model đắt hơn nếu vấn đề gốc là môi trường/test/contract.

---

# 10. Mức cấu hình theo quy mô dự án

## 10.1 MVP / dự án nhỏ

| Vai trò cần thiết | Cấu hình gợi ý |
|---|---|
| Leader | Opus 5.5 |
| Worker tổng hợp | DeepSeek Flash cho task nhỏ/trung bình; Sonnet cho task khó |
| Reviewer | Sonnet 5.5; Opus cho phần critical |
| QA | Scripts/test runner; Flash chỉ hỗ trợ triage |
| Orca | Deterministic |

Không tạo Backend Agent, Frontend Agent, Database Agent riêng nếu khối lượng chưa đủ. Một Worker có thể thực hiện nhiều task độc lập theo module khi capability phù hợp.

## 10.2 Dự án vừa, nhiều module

| Vai trò cần thiết | Cấu hình gợi ý |
|---|---|
| Leader | Opus 5.5 |
| Module planner / tech lead | Sonnet 5.5 |
| Backend / Frontend / DB Worker | Flash mặc định; Sonnet theo task complexity |
| Reviewer | Sonnet 5.5 độc lập với coder |
| Security Reviewer | Opus khi có risk surface đáng kể |
| QA | Deterministic suite + Flash triage + Sonnet test strategy khi cần |
| Orca | Deterministic |

Tăng số lượng Worker chỉ khi dependency DAG, tài nguyên, worktree và khả năng review cho phép chạy song song thật sự.

## 10.3 Dự án lớn / thương mại / nhiều domain

| Vai trò cần thiết | Cấu hình gợi ý |
|---|---|
| Leader | Opus 5.5 |
| Architecture authority | Opus 5.5; Fable cho escalation cực khó |
| Domain/module planners | Sonnet 5.5 |
| Implementation pool | Flash cho task bounded; Sonnet cho task khó/risk cao |
| Independent reviewer | Sonnet; Opus cho critical/architecture |
| Security reviewer | Opus và/hoặc human specialist theo risk |
| QA / Test engineering | Deterministic automation; Sonnet cho strategy; Flash cho triage |
| Release / DevOps | Sonnet cho thiết kế; Flash cho task template đơn giản; deterministic CI/CD |
| Orca | Deterministic, durable execution state và monitoring |

Không được mặc định dự án lớn phải có nhiều Agent cố định. Số lượng Agent phải do workload, dependency, quyền hạn, concurrency và ngân sách quyết định.

---

# 11. Model policy mẫu để Leader chuyển thành Project Profile

Đây là **pseudo-policy tham khảo**, không phải cấu hình thực thi trực tiếp. Leader phải chuyển thành schema/cấu hình đúng của framework và adapter thực tế.

```yaml
model_allocation_policy:
  profile_name: "balanced_power_cost"
  default_orchestrator: "orca"
  execution_mode: "ORCA_MANAGED"

  runtime_registry:
    claude_runtime:
      executable: "claude"
      provider: "anthropic"
      models:
        leader: "claude-opus-5-5"
        standard: "claude-sonnet-5-5"
        advanced: "claude-opus-5-5"
        expert_escalation: "claude-fable-5-2"
    opencode_runtime:
      executable: "opencode"
      provider: "deepseek"
      model_api_id: "deepseek-flash"
      model_ref: "VERIFY_FROM_OPENCODE_MODELS_CATALOG"

  role_defaults:
    project_leader: "claude_runtime.leader"
    solution_architect: "claude_runtime.standard"
    bounded_implementation_worker: "opencode_runtime.default"
    complex_implementation_worker: "claude_runtime.standard"
    independent_reviewer: "claude_runtime.standard"
    critical_reviewer: "claude_runtime.advanced"
    security_reviewer: "claude_runtime.advanced"
    qa_triage: "opencode_runtime.default"
    documentation: "opencode_runtime.default"

  escalation:
    flash_to_sonnet:
      - "task scope crosses multiple modules"
      - "business logic ambiguity cannot be resolved from contract"
      - "two evidence-backed implementation attempts failed"
    sonnet_to_opus:
      - "architecture or critical security risk"
      - "cross-domain consistency problem"
      - "complex debugging remains unresolved"
    opus_to_fable:
      - "opus_high_effort_eval_failed"
      - "long_horizon_reasoning_requires_exception"

  safeguards:
    max_retries_per_stage: 2
    require_independent_review: true
    require_deterministic_tests: true
    do_not_skip_security_gate_for_cost: true
    prohibit_competing_orchestrators: true
    require_context_package: true
    require_cost_telemetry_when_supported: true
```

---

# 12. Telemetry và cách đánh giá model nào thật sự tối ưu

Không nên kết luận Flash rẻ hơn nghĩa là luôn hiệu quả hơn. Cần đo năng suất và chất lượng hoàn thành.

## 12.1 Metrics bắt buộc nên thu thập

| Metric | Ý nghĩa |
|---|---|
| Input tokens / Output tokens | Lượng Token từng task/agent/model |
| Cache read/write tokens | Mức reuse prompt cache nếu provider báo cáo |
| Tool calls | Số lần gọi công cụ và kết quả |
| Retry count | Số lần thử lại |
| Rework rate | Tỷ lệ task phải sửa lại sau review |
| Acceptance rate | Tỷ lệ task được chấp nhận ngay hoặc sau sửa |
| Review defect rate | Lỗi reviewer phát hiện theo mức độ |
| Test pass rate | Kết quả kiểm thử deterministic |
| Duplicate context/read rate | Tỷ lệ nội dung bị đọc/gửi lặp không cần thiết |
| Cost per accepted task | Chi phí trên task được chấp nhận |
| Cost per accepted feature | Chi phí trên feature/milestone được nghiệm thu |
| Time to accepted result | Thời gian từ dispatch đến khi được chấp nhận |

## 12.2 Pilot trước khi áp dụng rộng

Leader nên chọn một tập task đại diện cho dự án, gồm:

- CRUD/API đơn giản;
- Business logic trung bình;
- UI có nhiều trạng thái;
- Database migration;
- Integration/webhook;
- Bug khó;
- Task có security impact;
- Review code độc lập.

Chạy thử Flash và Sonnet trên các task tương đương nhưng **không để hai Agent ghi đè cùng worktree**. So sánh acceptance rate, defect, retry, thời gian và cost per accepted task. Sau pilot, cập nhật Routing Policy dựa trên dữ liệu thực tế.

Không đặt target tiết kiệm phần trăm Token tùy tiện trước khi có baseline.

---

# 13. Quyền hạn và giới hạn của Agent

| Role | Được phép | Không được phép |
|---|---|---|
| Leader | Phân tích, đề xuất architecture, tạo plan, quyết định theo authority đã cấp | Trực tiếp thay Orca quản lý lifecycle task trong cùng Run |
| Orca | Kiểm tra policy, dispatch, retry, checkpoint, cancel, QA gate, merge queue | Tự thay đổi scope/architecture/acceptance criteria |
| Flash Worker | Sửa code trong task scope, chạy test được cấp quyền, báo cáo evidence | Thay public contract, đổi architecture, tự merge vào dev |
| Sonnet Worker | Tương tự Worker, với task có complexity cao hơn | Mở rộng scope không được duyệt |
| Reviewer | Đọc diff/contract/evidence, ghi findings và approve/reject theo quyền | Tự sửa code của task đang review trừ khi được giao task sửa riêng |
| Security Reviewer | Phân tích security risk và yêu cầu remediation | Tự bỏ qua human approval hoặc policy bắt buộc |
| QA | Chạy test và báo cáo kết quả | Tự tuyên bố pass khi test chưa chạy hoặc evidence thiếu |

---

# 14. Prompt mẫu để nạp tài liệu này cho Claude Code Leader

Sử dụng prompt dưới đây khi bắt đầu một dự án mới. Nạp kèm Project Brief, Framework Core/Project Profile hiện hành và file gợi ý này.

```text
Bạn là Project Leader / Planning Authority của Agent Team.

Hãy đọc và sử dụng tài liệu AGENT MODEL ALLOCATION GUIDE như một nguồn gợi ý để xây dựng phương án phân bổ Agent, Runtime và Model riêng cho dự án hiện tại.

Bối cảnh runtime được phép sử dụng:
- Claude Code: dùng cho Leader và các Agent cần model Claude.
- OpenCode + DeepSeek provider: dùng DeepSeek Flash làm lực lượng thực thi tiết kiệm chi phí.
- Orca: Execution Orchestrator duy nhất trong profile ORCA_MANAGED.

Yêu cầu:
1. Phân tích scope, domain, stack, kiến trúc, module, security surface, yêu cầu UX/UI, mức rủi ro, độ phức tạp và khả năng kiểm thử của dự án.
2. Không tạo Role/Agent chỉ để đủ danh sách. Đề xuất số lượng Agent tối thiểu nhưng đủ năng lực; có thể gộp Role hoặc tách Role theo workload.
3. Lập bảng phân bổ theo từng Role VÀ từng loại Task, bao gồm:
   - Role / capability;
   - Task types;
   - Runtime thực thi;
   - Model chính xác (model ID/API ID);
   - Model fallback/escalation;
   - Lý do chọn theo chất lượng/chi phí;
   - Permission boundary;
   - Context Package cần cấp;
   - Worktree/ownership;
   - Test/evidence cần bàn giao.
4. Ưu tiên DeepSeek Flash qua OpenCode cho task Low/Medium có contract rõ và có cách xác minh deterministic.
5. Dùng Claude Sonnet cho task phức tạp hơn, nhiều module, debugging khó vừa phải và independent review.
6. Dùng Claude Opus cho Leader, architecture decision, critical review, security và task High/Critical.
7. Chỉ đề xuất Claude Fable khi có lý do escalation cụ thể; không dùng làm model mặc định.
8. Orca phải ưu tiên deterministic orchestration. Không gọi LLM cho dependency, queue, timeout, retry, state transition, lint, build hoặc test mà script có thể xử lý.
9. Tạo Model Registry/Model Routing Policy riêng cho dự án. Phải kiểm tra model ID và tính khả dụng trong phiên bản Claude Code/OpenCode thực tế; không tự đoán provider/model ID.
10. Thiết kế escalation có điều kiện, retry limit, stop condition và không để Agent lặp vô hạn.
11. Tạo Context Strategy: chỉ cấp task context liên quan; ưu tiên Git diff, file/symbol liên quan, contract và evidence; không gửi toàn bộ repo/chat history/documents cho mỗi Agent.
12. Không hạ cấp Security, Review, QA hoặc test gate chỉ để tiết kiệm Token.
13. Tách rõ điều gì đã được xác minh, điều gì mới là đề xuất, điều gì chưa cấu hình/chưa khả dụng.
14. Không tự sửa Framework Core hoặc kích hoạt thực thi chỉ vì tài liệu gợi ý. Trước tiên hãy xuất bản Project-specific Agent Allocation Proposal và chờ workflow phê duyệt theo policy hiện hành.

Đầu ra cần có:
A. Tóm tắt kiến trúc Team đề xuất.
B. Role × Task × Runtime × Model matrix.
C. Model Registry với ID đã xác minh hoặc đánh dấu NEEDS_VALIDATION.
D. Escalation/Fallback policy.
E. Context/Token optimization policy.
F. Permission và worktree boundaries.
G. Review/QA/Security gates.
H. Rủi ro, giả định, điểm cần Owner quyết định.
I. Pilot plan và metrics để xác minh model allocation.

Hãy tối ưu theo cost per accepted task/feature, không chỉ theo giá Token. Chất lượng, bảo mật và khả năng bảo trì là các ràng buộc bắt buộc.
```

---

# 15. Checklist trước khi áp dụng phương án Leader đề xuất

- [ ] Đã đọc Project Brief và Project Profile hiện tại.
- [ ] Đã xác định module map, stack, domain và security surface.
- [ ] Không tạo Agent/Role dư thừa.
- [ ] Mọi Role đều có capability, task scope và acceptance criteria.
- [ ] Runtime đã được xác minh có cài đặt và hoạt động.
- [ ] Model ID/provider đã được xác minh qua catalog/runtime thực tế.
- [ ] OpenCode đã xác nhận provider DeepSeek và model `deepseek-flash` hoạt động với tool calling cần thiết.
- [ ] Claude Code đã xác nhận model/effort phù hợp với quyền truy cập hiện tại.
- [ ] DeepSeek Flash chỉ nhận task có contract đủ rõ và giới hạn phạm vi.
- [ ] Reviewer độc lập với coder.
- [ ] Security/QA/test gates không bị bỏ qua.
- [ ] Orca là orchestrator duy nhất của Run.
- [ ] Có escalation, retry limit, timeout, stop condition.
- [ ] Có context package, handoff schema và evidence references.
- [ ] Có telemetry hoặc kế hoạch đo cost per accepted task.
- [ ] Owner đã phê duyệt Project-specific Agent Allocation Proposal.

---

# 16. Nguồn tham khảo chính thức

Các model ID và mức giá cần được kiểm tra lại trước mỗi lần lập ngân sách hoặc thay đổi cấu hình. Tài liệu này không khóa cứng model version cho toàn bộ vòng đời framework.

1. Anthropic – Models overview: https://platform.claude.com/docs/en/models/overview
2. Anthropic – Pricing: https://platform.claude.com/docs/en/about-claude/pricing
3. Anthropic – Claude Code documentation: https://docs.anthropic.com/en/docs/claude-code/overview
4. DeepSeek – Models & Pricing: https://api-docs.deepseek.com/quick_start/pricing/
5. DeepSeek – Integrate with OpenCode: https://api-docs.deepseek.com/quick_start/agent_integrations/opencode/
6. OpenCode – Models: https://opencode.ai/docs/models/

---

# 17. Nguyên tắc cuối cùng

1. Đây là **gợi ý phân bổ**, không phải cấu hình bắt buộc của Framework Core.
2. Leader phải chọn model theo **task**, không chỉ theo tên Role.
3. DeepSeek Flash nên xử lý phần lớn task bounded Low/Medium sau khi pilot xác nhận chất lượng trên codebase thực tế.
4. Sonnet là tầng nâng cấp hợp lý trước khi dùng Opus cho task khó.
5. Opus dành cho Leader, kiến trúc và nhiệm vụ có rủi ro/giá trị quyết định cao.
6. Fable là escalation hiếm, không phải model mặc định.
7. Orca phải deterministic-first và là orchestrator duy nhất.
8. Tối ưu Token bằng context đúng, tool deterministic, giảm retry và routing hợp lý; không bằng cách bỏ review/test/security.
9. Đo bằng cost per accepted task/feature và chất lượng thực tế, không dựa vào cảm giác model nào “rẻ hơn”.
10. Luôn xác minh model/runtime/giá hiện hành trước khi triển khai.
