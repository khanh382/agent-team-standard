# AGENT MODEL ALLOCATION GUIDE — AUTONOMOUS CLI / HEADLESS (v4)

Hướng dẫn thiết lập hệ thống **Multi-Agent tự động điều phối hoàn toàn (100% Autonomous)** thông qua CLI / Orchestrator Script / Git Worktree mà **không cần mở Orca Desktop**. Phù hợp để treo máy chạy batch xuyên đêm hoặc chạy trên server/VPS.

> Đây là **profile phân bổ model** cho luồng headless. Chính sách chung (kích thước task, review, ngân sách, Git/CI) theo `UNIVERSAL EXECUTION & COST OPTIMIZATION GUIDE.md`; khi hai file mâu thuẫn, file UNIVERSAL thắng.

---

## 1. Kiến trúc tự động hóa không qua Orca (Headless Pipeline)

Khi loại bỏ Orca Desktop, vai trò quản lý trạng thái và điều phối vòng lặp được chuyển giao cho **Master Orchestrator Agent** kết hợp với các **Hook/Script tự động**:

1. **Giai đoạn 1 — Khởi tạo Plan (1 lần duy nhất):**
   - Chạy CLI `claude --model claude-opus-5-5` với yêu cầu dự án + file hướng dẫn này.
   - Opus sinh ra bộ khung điều phối tự động gồm: `plan.json` (DAG đồ thị phụ thuộc giữa các task), `profile.json`, và kịch bản chạy `orchestrator.sh` (hoặc `agent_team.py`).
2. **Giai đoạn 2 — Vòng lặp thực thi tự trị (Autonomous Execution Loop):**
   - Kích hoạt **Master Orchestrator** chạy bằng **Claude Sonnet 5.5** (`claude --model claude-sonnet-5-5`).
   - Orchestrator tự động tạo các `git worktree` tương ứng với các task không phụ thuộc lẫn nhau trong `plan.json`, sau đó spawn đồng thời **2–3 tiến trình nền OpenCode (`opencode run ...`)** để code song song.
3. **Giai đoạn 3 — Chuỗi kiểm duyệt tự động (Self-Healing Gate):**
   - Mỗi Worker hoàn thành task sẽ kích hoạt Git Hook / Script kiểm tra theo thứ tự:
     `[1. Test/Lint Runner] ➔ [2. Reviewer 1 (T0 GLM-5.3-Flash / T1 GLM-5.3 / T2 Kimi khi tranh chấp)] ➔ [3. T3 Claude Sonnet khi vượt trần] ➔ [4. T4 Opus chỉ khi review_focus] ➔ [5. Auto-Merge vào nhánh dev]`.
   - Nếu fail ở bước nào, hệ thống tự động gửi log lỗi ngược lại cho Worker sửa (tối đa 3 vòng review, thống nhất với `UNIVERSAL` §6). Nếu sau vòng 3 vẫn không pass, hệ thống tự động gọi **T3 `claude-sonnet-5-5`** (nơi vượt trần leo) để phân tích nguyên nhân gốc rễ hoặc tạm khóa task đó (`BLOCKED`) để không làm nghẽn các nhánh khác. **Opus (T4) không phải trần leo tự động**: chỉ vào khi task có `review_focus: security`/`architecture` hoặc Leader chọn tay — giữ ngân sách Opus cho `architect`.

---

## 2. Sơ đồ phân bổ vai trò & Model (Tối ưu cho chạy treo máy 24/7)

| Vai trò hệ thống | Tiến trình / Runtime | Model chỉ định | Cơ chế hoạt động & Giới hạn an toàn |
| :--- | :--- | :--- | :--- |
| **`architect` (Planner & Final Audit)** | Claude Code CLI (On-demand) | `claude-opus-5-5` | Chạy 1 lần đầu để lập DAG `plan.json` và 1 lần cuối cùng khi 100% task trong `plan.json` đã merge vào `dev`. |
| **`orchestrator` (Master Controller)** | Claude Code CLI (Daemon/Loop) | `claude-sonnet-5-5` | Đọc trạng thái `plan.json`, tạo/xóa `git worktree`, gọi subprocess `opencode run`, xử lý git merge. Giới hạn sleep/poll mỗi 30s để không đốt token rỗng. |
| **`worker_pool` (2–3 Subprocesses)** | OpenCode CLI (`opencode run`) | `deepseek-flash` — xem quy tắc chọn nguồn ở **mục 2.1** | Mỗi worker bị cô lập trong 1 `git worktree` và 1 thư mục biến môi trường riêng. Tự động reset session sau mỗi task để giữ cache. |
| **`gate_reviewer_1` (T0 — Reviewer chính)** | OpenCode CLI (`opencode run`) | **Có Go:** `opencode-go/glm-5.3-flash`<br>**Không có Go:** `deepseek-flash` theo **mục 2.1** | Phiên mới, chỉ nhận `spec` + `git diff`, không dùng lại session của Worker. Chạy ngay sau khi `npm test` / `pytest` pass; mặc định cho `low`/`medium`. |
| **`gate_reviewer_1b` (T1 — Review sâu)** | OpenCode CLI (`opencode run`) | **Có Go:** `opencode-go/glm-5.3` | Mặc định cho `high` (và `critical` không có `review_focus`); diff lớn/chạm contract cũng lên T1. |
| **`gate_reviewer_on_demand` (T2 — Phản biện độc lập)** | OpenCode CLI (`opencode run`) | **Có Go:** `opencode-go/kimi-k3.1-pro` | **Chỉ** khi T1 mâu thuẫn với Coder hoặc T0 (verdict/finding tranh chấp). Tối đa **1 lần/task**, ghi lý do. |
| **`gate_reviewer_2` (T3 — Vấn đề khó)** | Claude Code CLI (Subprocess) | `claude-sonnet-5-5` | Nơi task **vượt trần 2 lần leo** và các vấn đề khó. Nhận `git diff dev...task-branch`; trả JSON `{ "status": "APPROVED" hoặc "CHANGES_REQUESTED", "comments": "..." }`. |
| **`gate_reviewer_opus` (T4 — Kiến trúc/bảo mật)** | Claude Code CLI (Subprocess) | **Có Go:** `claude-opus-5-5`<br>**Không có Go:** không dùng role này; `critical` lên Opus qua `emergency_escalator` như mục 2 | **Chỉ** khi task có `review_focus: security`/`architecture` (vào thẳng vòng 1, không leo) hoặc Leader chọn tay. Giữ ngân sách Opus cho `architect`. |
| **`emergency_escalator` (Gỡ kẹt)** | Claude Code CLI (Subprocess) | `claude-sonnet-5-5` (`claude-opus-5-5` khi task `risk: critical` và còn quota) | Chỉ kích hoạt khi task đã qua vòng review thứ 2 mà vẫn chưa pass (trước khi chạm trần 3 vòng) hoặc task gắn cờ `risk: critical` (task chạm auth/phân quyền, tiền, migration, bảo mật phải gắn `critical`). |

> **Nếu có OpenCode Go:** reviewer chạy phân tầng ở **mục 2.4** (T0 GLM-5.3-Flash → T1 GLM-5.3 → T2 Kimi khi tranh chấp → T3 Sonnet khi vượt trần → T4 Opus chỉ khi `review_focus`) → giảm mạnh quota Claude, giữ Opus cho `architect` và task kiến trúc/bảo mật.
>
> **Nếu dùng Claude Code gói $20 (Pro):** (a) Opus 5.5 vẫn dùng được nhưng **quota thấp** — chỉ giữ Opus cho `architect` (1 lần đầu + 1 lần cuối) và `emergency_escalator` khi task thật sự critical (còn lại Sonnet); nếu quota sắp cạn thì hạ các vai này xuống `claude-sonnet-5-5` + chủ dự án duyệt tay. (b) **Không** để `orchestrator` là LLM poll 24/7 — vòng lặp chính phải là **script xác định**, chỉ gọi Sonnet khi có sự kiện/quyết định.

### 2.1 Quy tắc chọn nguồn cho `deepseek-flash` (áp dụng cho `worker_pool` và mọi Agent dùng Flash)

Trước khi sinh `auto_orchestrator.py`/`profile.json`, script phải kiểm tra xem máy chạy **có OpenCode Go** hay không (chạy `opencode models` và tìm provider `opencode-go`). Sau đó áp dụng đúng thứ tự sau, **không tự ý đảo ngược**:

> **Ngoại lệ duy nhất:** *định tuyến theo giờ/quota* ở **mục 2.2** — chỉ áp cho **task mới**, phải là policy đã duyệt trong `profile.json`. Mọi thay đổi provider *trong lúc chạy* thuộc **mục 2.3 (fallback sự cố)**, không phải quyền tuỳ ý của script hay Worker.

| Tình huống | Model chính (primary) | Fallback tự động | Ghi chú |
| :--- | :--- | :--- | :--- |
| **CÓ OpenCode Go** | `opencode-go/deepseek-v4.1-flash` | `deepseek/deepseek-flash` (DeepSeek API chính chủ) | Ưu tiên dùng hạn mức của gói. Khi gặp `429 Rate Limit` / `503` / hết hạn mức → tự động chuyển sang API cho phần còn lại của phiên chạy. |
| **KHÔNG có OpenCode Go** | `deepseek/deepseek-flash` | Không cần (hoặc model Claude nếu có) | Dùng thẳng DeepSeek API, bỏ hẳn provider `opencode-go` khỏi cấu hình để tránh lỗi "provider not found". Cần biến môi trường `DEEPSEEK_API_KEY`. |

**Cách cấu hình:**

- **Có OpenCode Go:** đặt `worker_pool` model = `opencode-go/deepseek-v4.1-flash`, cấu hình fallback `deepseek/deepseek-flash` trong `opencode.json`/`profile.json`. Chỉ bắt mã lỗi `429`, `503` hoặc lỗi hết hạn mức để fallback; **không** fallback khi lỗi code/logic (để Worker tự sửa và tránh đốt tiền vô ích).
- **Không có OpenCode Go:** đặt `worker_pool` model = `deepseek/deepseek-flash` và **không** khai báo provider `opencode-go`. Xóa cấu hình `opencode-go` còn sót trước khi chạy.
- Trong `auto_orchestrator.py`, log rõ nguồn đang dùng (`opencode-go` hay `deepseek-api`) và số lần đã fallback để dễ kiểm tra khi chạy xuyên đêm.
- Chạy thử `opencode run --model <model> "ping"` để xác nhận model resolve được trước khi spawn hàng loạt Worker. **Chỉ thấy `opencode-go` trong `opencode models` là chưa đủ**: nếu ping báo lỗi region (ví dụ "hosted outside Europe and the United States… Select Global"), chủ dự án phải tự quyết định bật **Global** trong cài đặt Privacy của OpenCode (code có thể được xử lý ngoài EU/US). Chưa bật hoặc không đồng ý thì coi như **KHÔNG có OpenCode Go** và dùng thẳng `deepseek/deepseek-flash`.

### 2.2 Định tuyến provider theo giờ & quota (chỉ áp cho task mới)

**Routing ≠ Fallback.** Routing là quyết định **trước khi task bắt đầu** (policy, deterministic trong script); fallback là phản ứng **sự cố trong task** (mục 2.3). Không trộn hai cơ chế, không để model/Worker tự quyết.

**Thứ tự ưu tiên khi các tiêu chí xung đột:**

```text
Đúng việc / test pass  >  Không đứt luồng (giữ provider + cache trong task)  >  Rẻ
Trong "rẻ":  cache (~30×)  >  chọn model  >  chọn nguồn  >  chọn giờ (2×)
```

**Mặc định: `opencode-go/deepseek-v4.1-flash` mọi giờ.** Chỉ lệch mặc định theo bảng sau, và **chỉ cho task mới** (chưa có lượt gọi model đầu tiên). Task đang chạy giữ nguyên provider tới hết task kể cả khi qua ranh giới giờ. Muốn rẻ hơn thì **lên lịch** cho task *bắt đầu* ở off-peak (scheduling) — không cắt/restart task giữa chừng (switching).

| Go còn | Ngày tới reset | Hành động |
| :--- | :--- | :--- |
| **> 30%** | bất kỳ | **Go** mọi giờ, không xét giá |
| **≤ 30%** | **> 3 ngày** | Task `high`/`critical` hoặc cần tương tác → **Go**; task nặng/batch ở off-peak → **DeepSeek API** (chỉ khi số dư ≥ $1.5) |
| **≤ 30%** | **≤ 3 ngày** | **Go** mọi giờ — xả hết trước reset |
| **= 0** | — | **DeepSeek API** nếu số dư ≥ $1.5; dưới sàn → nạp; chưa nạp được → thang ở mục 3.1 |

**Quy tắc phụ:**

- Quota Go là **use-it-or-lose-it**: mục tiêu là dùng hết **sát ngày reset**, không để cạn giữa chu kỳ.
- **Sàn API $1.5:** dưới mức này thì cảnh báo + nạp, **không dispatch batch mới**; script không được chạy API xuống ~$0.
- Peak/off-peak **chỉ áp cho DeepSeek API**, không áp cho `opencode-go`.
- Không ping-pong: đã theo nhánh nào thì giữ tới hết task; task kế tiếp mới tính lại.

**Nơi lưu cấu hình:** default trong guide này; project override **tối thiểu, optional** ở `profile.json` (`team.provider_routing` — thiếu field thì dùng default); trạng thái runtime (quota, ngày reset, số dư) ở `.agent-team/state/provider_state.json` (đã gitignore). `auto_orchestrator.py` đọc `provider_routing` lúc lập dispatch và log nguồn đã chọn.

### 2.3 Fallback (xử lý sự cố) — danh sách lỗi đóng

Fallback **chỉ** kích hoạt bởi lỗi hạ tầng, do runtime/script bắt — **không** do model tự quyết:

- `429`, `503`, `5xx` từ provider, timeout hoặc lỗi mạng, **hết quota** OpenCode Go, **hết số dư** DeepSeek API, lỗi auth của provider đang dùng.

**Không** phải lý do fallback: model trả lời kém, test/review fail, context overflow (compact hoặc retry cùng provider), "thử model khác", "giờ này rẻ hơn", "hết tiền nên đổi model".

**Quy tắc:**

1. **Một chiều trong task:** đã fallback sang API thì ở API tới hết task (tránh flapping, giữ cache); task sau mới xét lại theo mục 2.2.
2. **Thang đúng thứ tự:** `Go → DeepSeek API → deepseek-v4.1-flash-free (chỉ low/medium, ở ranh giới task) → BLOCKED (high/critical)`. Hết số dư API giữa task thì **quay về Go nếu còn quota** là fallback hợp lệ.
3. **Ghi log vào `.agent-team/state/provider_state.json`:** `from → to`, reason code, thời điểm, SHA, `fallback_count`; kèm handoff ngắn và lưu ý **lượt gọi đầu ở nguồn mới mất prompt cache**.
4. **Không tự chuyển Sonnet** vì cạn quota/số dư. Chỉ đổi khi có xác nhận rõ ràng trong `profile.json`/biến môi trường.

#### Đổi nguồn có giữ ngữ cảnh không?

Ngữ cảnh thuộc **session OpenCode**, không thuộc model và không thuộc Orca/script.

- **Giữ ngữ cảnh:** `auto_orchestrator.py` phải respawn **đúng session** với model khác, cùng `git worktree`:
  `opencode run --session <ses_id> --model deepseek/deepseek-flash`
  Model mới đọc lại toàn bộ lịch sử, tool call/output, file đã đọc và plan. Chỉ **mất prompt cache ở lượt đầu** (cache-miss toàn bộ).
- **Mất ngữ cảnh:** chạy `opencode run` mới **không** `--session`, tạo worker mới, hoặc worktree khác. Khi đó **bắt buộc handoff**: trạng thái task + `git diff`/SHA + finding còn mở + bước còn lại.
- Script phải **lưu `ses_id` theo task** trong `.agent-team/state/<task_id>.json` để còn resume được; log cả `ses_id`, `from`, `to`, `reason`.
- Ưu tiên **cùng family** (`opencode-go/deepseek-v4.1-flash` ↔ `deepseek/deepseek-flash`) để không lệch format tool call; tránh nhảy sang model có context window nhỏ hơn (dễ compact, mất chi tiết); đổi ở **ranh giới lượt**, không replay prompt đã gửi. Cú pháp theo OpenCode v2.4.x — kiểm tra `opencode run --help` nếu nâng version.

### 2.4 Phân tầng Reviewer khi có OpenCode Go

**Điều kiện áp dụng:** máy chạy **có `opencode-go`** và các model reviewer resolve được (kiểm tra `opencode models`). **Không có OpenCode Go → giữ nguyên như hiện tại:** `gate_reviewer_1` = `deepseek-flash` (mục 2.1), `gate_reviewer_2` = `claude-sonnet-5-5`, Opus (nếu cần) qua `emergency_escalator` như mục 2; `review_focus` **không có hiệu lực**. Toàn bộ phân tầng T0–T4, `review_focus`, trần leo và ledger dưới đây **chỉ thuộc nhánh có Go**.

**Nguyên tắc:** review là việc **giá trị cao, ít token** → chạy trên Go (phí phẳng) để giảm quota Claude; nhưng **không hạ chất lượng** ở task khó — leo thang theo tầng với trigger **xác định** (script quyết, không để model tự chọn).

| Tầng | Model | Vai trò |
| :--- | :--- | :--- |
| **T0** | `opencode-go/glm-5.3-flash` | Reviewer chính, mặc định cho `low`/`medium` |
| **T1** | `opencode-go/glm-5.3` | Review sâu, mặc định cho `high` (và `critical` không có `review_focus`) |
| **T2** | `opencode-go/kimi-k3.1-pro` | Phản biện độc lập khi T1 **mâu thuẫn với Coder hoặc T0** |
| **T3** | `claude-sonnet-5-5` | Vấn đề khó; nơi task **vượt trần leo** sẽ đến |
| **T4** | `claude-opus-5-5` | **Chỉ** kiến trúc, bảo mật, quyết định quan trọng |

**Luật định tuyến (script quyết, deterministic):**

1. Task gắn `review_focus: security` hoặc `architecture` → **vào thẳng T4 ở vòng 1**, không leo qua tầng dưới và **không tính là leo tầng**.
2. `low`/`medium` → **T0**. `high`/`critical` không có `review_focus` → **T1**. `critical` **không** tự động lên Opus.
3. **T2** chỉ khi T1 mâu thuẫn với Coder hoặc với T0 (verdict/finding tranh chấp); **tối đa 1 lần/task**, ghi lý do.
4. **Trần leo: tối đa 2 lần/task.** T0 fail vòng 2 → **T1** (tính 1 lần leo). Quá trần → **T3 Sonnet**, **không tới Opus**. Opus chỉ vào qua `review_focus` hoặc Leader chọn tay.
5. **Cấm hạ tầng:** đã lên tầng nào thì không quay lại tầng thấp hơn trong cùng task; task sau mới tính lại.
6. **Go hết quota giữa đợt:** reviewer lên thẳng T3 Sonnet (đã duyệt ở cổng kế hoạch) và ghi event — **không bỏ review**, không tự hạ xuống model free cho task `high`/`critical`.
7. **Model không resolve được** (không có trong `opencode models`) → coi tầng đó không khả dụng và **lên tầng trên** (T0→T1→T3), không hạ xuống model yếu hơn; không đoán ID.

**Quy tắc chung:**

1. **Session mới cho mỗi vòng review**, chỉ nhận `spec` + `git diff` (+ findings cũ nếu delta). Không đọc chat của Worker, không dùng lại session của tầng trước.
2. Reviewer phải **khác model Coder** (DeepSeek) — GLM/Kimi thoả.

> **Ngân sách Opus:** chỉ dùng cho `architect` (Final Audit), task có `review_focus` và trường hợp Leader chọn tay. Không dùng Opus ở vòng lặp, không dùng làm "trần leo tự động".

#### Review ledger & chống đứt mạch

Đổi tầng **không được** làm review bị giãn đoạn. Bốn điều kiện bắt buộc:

1. **Ledger là nguồn sự thật:** mỗi task có `.agent-team/state/<task_id>.json` chứa `review.tier`, `review.start_tier`, `review_focus`, `round`, `tier_jumps`, `rubric_version` và danh sách finding (`id`, `severity`, `status`, `tier`, `sha`). Tầng mới **bắt buộc** nhận ledger + `prev_sha..new_sha`; không đọc chat Worker, nhưng **không được bỏ rơi finding cũ**.
2. **Lượt đầu của mỗi tầng là FULL review** trên toàn diff; chỉ các vòng sau **trong cùng tầng** mới là delta. Không để tầng mới chỉ nhìn phần tầng trước đã flag.
3. **Trần leo tầng:** tối đa **2 lần nhảy/task**. Quá trần → **T3 Sonnet**, không tới Opus. **Cấm hạ tầng** trong cùng task.
4. **Cùng rubric + cùng JSON schema** cho mọi tầng (`APPROVED`/`CHANGES_REQUESTED`, finding ID, mức độ); ngân sách ngữ cảnh như Sonnet: `spec` + `git diff` + file liên quan trực tiếp. Không có chuyện "mỗi model một kiểu đạt".

**Hiệu chuẩn 10–15 task đầu:** theo dõi first-pass approval rate theo tầng, escaped defect sau merge, số vòng/task, số lần nhảy tầng/task, chi phí trên mỗi PR merge. Nếu escaped defect của T0 cao hơn baseline Sonnet → **dịch ngưỡng** (đẩy `medium` lên T1, siết rubric/context), không bỏ tiering.

**Cấu hình `profile.json` (khi có Go):**

- `team.roles.reviewer.model = "opencode-go/glm-5.3-flash"` (T0; hoặc `gate_reviewer_1` trong profile headless)
- `team.reviewer_by_risk.high.model = "opencode-go/glm-5.3"` (T1)
- `team.reviewer_by_risk.critical.model = "opencode-go/glm-5.3"` (mặc định T1). Script **override sang `claude-opus-5-5`** khi task có `review_focus: security|architecture` hoặc Leader chọn tay; vượt trần → `claude-sonnet-5-5`.

---

## 3. Cơ chế tự bảo vệ khi không có người giám sát (Guardrails)

Vì không có giao diện Orca để con người theo dõi trực tiếp, bắt buộc phải cấu hình 4 chốt an toàn sau trong script điều phối:

1. **Ngắt mạch vòng lặp vô hạn (Circuit Breaker):**
   - Mỗi task chỉ được phép chạy tối đa **25 tool calls** hoặc **3 vòng review**. Nếu vượt quá, Orchestrator tự động đánh dấu `BLOCKED`, lưu log ra `reports/blocked_tasks.md` và chuyển sang task kế tiếp thay vì để Agent tự sửa qua lại đốt sạch tiền API lúc nửa đêm.
2. **Định tuyến ưu tiên giờ thấp điểm (Off-Peak Scheduler):**
   - Chỉ áp cho **DeepSeek API**: giá off-peak bằng **50% giá peak**. Theo bảng giá DeepSeek từ 16/08/2026, **peak = 08:00–11:00 và 13:00–17:00 (giờ VN), Thứ 2–Thứ 6** (UTC `01:00–04:00` và `06:00–10:00`, trừ ngày lễ TQ); **mọi khung còn lại + cuối tuần là off-peak** (khung **11:00–13:00** cũng off-peak).
   - Scheduler được **dời giờ bắt đầu** task nặng để rơi vào off-peak, nhưng **không** đổi provider giữa task. Việc chọn provider cho task mới theo **mục 2.2**; nhớ kiểm tra lại bảng giá định kỳ vì DeepSeek đã đổi khung giờ ít nhất một lần.
3. **Tự động chuyển mạch Provider (Auto-Failover):**
   - Chỉ theo **mục 2.3** (danh sách lỗi đóng, một chiều trong task). Nếu **có OpenCode Go**, dùng `opencode-go/deepseek-v4.1-flash` làm primary; bắt `429`/`503`/hết quota để chuyển sang `deepseek/deepseek-flash` (DeepSeek API) tới hết task. Nếu **không có OpenCode Go**, dùng thẳng `deepseek/deepseek-flash` và không khai báo provider `opencode-go`.
   - Fallback **không** phải công cụ để tối ưu giá, để lách quota hay để "thử model khác".
4. **Hợp đồng giao tiếp chuẩn JSON (Structured Output):**
   - Mọi báo cáo giữa Worker, Reviewer và Orchestrator đều xuất ra file trạng thái `.agent-team/state/<task_id>.json` thay vì chat tự do, giúp Orchestrator (Sonnet 5.5) đọc trạng thái chỉ tốn vài trăm token mỗi vòng kiểm tra.

### 3.1 Ngân sách DeepSeek & chống cạn số dư (script phải tự bảo vệ)

Chi phí tham chiếu: **~$0.20/task**, 28 task **≈ $5–7**. Rủi ro chính là **cạn số dư giữa đêm** rồi script tự chuyển sang Sonnet. Script điều phối bắt buộc tích hợp:

1. **Pre-flight balance check:** trước khi start run, kiểm tra số dư DeepSeek (balance endpoint hoặc biến cấu hình `DS_MIN_BALANCE`). Nếu **< $5** thì **không dispatch**, in cảnh báo và dừng — tuyệt đối không chạy tiếp với số dư thấp. Với đợt batch, yêu cầu số dư **≥ (số task × $0.7) + $1**.
2. **Auto-recharge & cảnh báo:** bật auto-recharge khi **< $1** (khuyến nghị **$1.5** nếu hay chạy batch), nạp $5; cảnh báo 70%/90% hạn mức tháng của DeepSeek. Nếu nền tảng không có auto-recharge, dùng cron/script kiểm tra số dư và nhắc nạp.
3. **Cấm tự chuyển Sonnet khi hết số dư:** script phải đánh dấu `BLOCKED`, ghi lý do và báo chủ dự án. Chỉ đổi model khi có xác nhận rõ ràng trong `profile.json`/biến môi trường.
4. **Thang fallback khi hết tiền (đúng thứ tự):**

| Tình huống | Hành động |
| :--- | :--- |
| Còn tiền | DeepSeek API trả phí |
| Sắp hết (< $1.5) | Cảnh báo + nạp; **không start batch mới** |
| Hết tiền giữa task, Go còn quota | Quay về `opencode-go/deepseek-v4.1-flash` (fallback hợp lệ theo mục 2.3), ghi event |
| Hết tiền, chưa nạp được, Go hết quota | Task `low/medium`: chuyển `deepseek-v4.1-flash-free` (provider `opencode`) **ở ranh giới task**; task `high/critical`: **BLOCKED** chờ nạp |
| Mọi trường hợp | **Không tự chuyển Sonnet** vì cạn ví |

5. **Free model chỉ là van xả:** rate limit/context thấp hơn, độ ổn định không đảm bảo, và free tier có thể dùng dữ liệu để cải thiện model → **không gửi code nhạy cảm/bí mật**, chỉ dùng cho `low/medium`.
6. **Log chi phí từng task:** ghi `cost`, `tokens_input/output`, `cache_read` vào `.agent-team/state/<task_id>.json` để cuối đợt cộng sổ.
7. **Ngưỡng bất thường:** task **> ~$1** → gắn cờ `COST_ANOMALY` và kiểm tra context/review rounds/cache trước khi chạy task kế tiếp.

---

## 4. Prompt mẫu kích hoạt hệ thống tự động (Gửi cho Claude Opus 5.5)

```text
Đọc docs/project/ (requirements, architecture) và AGENT_MODEL_ALLOCATION_GUIDE_NORMAL.md.
Hãy thiết lập toàn bộ hạ tầng chạy tự động không cần Orca Desktop cho dự án này:
1. Tạo `plan.json` chia nhỏ toàn bộ dự án thành các task có đồ thị phụ thuộc (`depends_on`), kèm `paths` độc lập để chạy song song nhiều git worktree không xung đột.
2. Tạo cấu hình `.agent-team/project/profile.json` phân bổ:
   - `architect`: `claude-opus-5-5` — gói $20 vẫn có Opus nhưng quota thấp, chỉ dùng cho lần lập plan/nghiệm thu; nếu sắp cạn quota thì dùng `claude-sonnet-5-5` + chủ dự án duyệt tay
   - `emergency_escalator`: `claude-sonnet-5-5`; `claude-opus-5-5` chỉ khi task `risk: critical` và còn quota. Sonnet/Opus không viết code, chỉ phân tích rồi giao lại worker
   - `orchestrator` & `gate_reviewer_2`: `claude-sonnet-5-5` (vòng lặp chính là script; chỉ gọi Sonnet khi cần quyết định)
   - `worker_pool`: `deepseek-flash` theo mục 2.1 — nếu có OpenCode Go thì primary `opencode-go/deepseek-v4.1-flash` + fallback tự động `deepseek/deepseek-flash` (DeepSeek API) khi bị `429/503`/hết hạn mức; nếu không có OpenCode Go thì dùng thẳng `deepseek/deepseek-flash` và không khai báo provider `opencode-go`.
   - Reviewer theo **mục 2.4** (phiên mới, chỉ `spec` + `git diff`): **có Go** → T0 `gate_reviewer_1` = `opencode-go/glm-5.3-flash` (`low`/`medium`); T1 `gate_reviewer_1b` = `opencode-go/glm-5.3` (`high`, `critical` không nhãn); T2 `kimi-k3.1-pro` **chỉ khi T1 mâu thuẫn Coder/T0, tối đa 1 lần/task**; T3 `gate_reviewer_2` = `claude-sonnet-5-5` cho task vượt trần; T4 `claude-opus-5-5` **chỉ khi task có `review_focus: security`/`architecture`** (vào thẳng vòng 1) hoặc Leader chọn tay. **Không có Go** → giữ nguyên: `gate_reviewer_1` = `deepseek-flash`, `gate_reviewer_2` = `claude-sonnet-5-5`, `critical` lên Opus qua `emergency_escalator`; `review_focus` không có hiệu lực.
   - Định tuyến theo giờ/quota (mục 2.2) chỉ áp cho **task mới**, ghi vào `team.provider_routing` (optional, thiếu thì dùng default); **không** đưa số dư/quota runtime vào `profile.json`.
   - Fallback (mục 2.3) chỉ theo danh sách lỗi đóng, một chiều trong task; thang `Go → API → free (low/medium) → BLOCKED`; **không tự chuyển Sonnet**.
3. Sinh script điều phối tự động (`scripts/auto_orchestrator.py`) tích hợp sẵn: tự tạo git worktree, chạy worker song song, kiểm tra test runner, chạy 2 tầng review qua `git diff`, tự động merge khi APPROVED và ngắt mạch (Circuit Breaker) nếu fail quá 3 vòng. Bắt buộc thêm **pre-flight balance check** (dừng nếu số dư DeepSeek < $5 hoặc thấp hơn `số task × $0.7 + $1`), **log chi phí từng task**, và **cấm tự chuyển Sonnet khi chỉ hết số dư** (đánh dấu BLOCKED và báo chủ dự án; task low/medium có thể dùng `deepseek-v4.1-flash-free` ở ranh giới task).
4. Xuất lệnh CLI duy nhất để tôi kích hoạt toàn bộ hệ thống chạy tự động sau khi duyệt kế hoạch.
```

---

## 5. Lệnh khôi phục tự động (Headless Recovery)

Khi mở lại terminal sau sự cố ngắt quãng, chạy thẳng lệnh sau với **Claude Sonnet 5.5**:

```text
Đọc AGENTS.md và .agent-team/state/. Kiểm tra các git worktree đang dang dở, đối chiếu với plan.json và lịch sử git log nhánh dev. Dọn dẹp các tiến trình zombie, cập nhật lại trạng thái các task chưa merge về PENDING và tiếp tục chạy vòng lặp điều phối tự động.
Nếu dừng vì DeepSeek hết số dư: nạp thêm và chạy tiếp bằng `deepseek-flash`, không tự chuyển sang Sonnet. Nếu chưa nạp được: task low/medium dùng `deepseek-v4.1-flash-free` ở ranh giới task, task high/critical để BLOCKED; nếu OpenCode Go còn quota thì quay về `opencode-go/deepseek-v4.1-flash` (fallback hợp lệ theo mục 2.3). Task đang dở giữ nguyên provider tới hết task — chỉ task mới mới xét lại định tuyến theo mục 2.2. Trước khi chạy lại, kiểm tra số dư tối thiểu $5, log chi phí các task vừa chạy và báo tôi nếu có task vượt ~$1.
```