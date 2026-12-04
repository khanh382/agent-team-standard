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
     `[1. Test/Lint Runner] ➔ [2. OpenCode Pro First-Review] ➔ [3. Claude Sonnet Diff-Review] ➔ [4. Auto-Merge vào nhánh dev]`.
   - Nếu fail ở bước nào, hệ thống tự động gửi log lỗi ngược lại cho Worker sửa (tối đa 3 vòng review, thống nhất với `UNIVERSAL` §6). Nếu sau vòng 3 vẫn không pass, hệ thống tự động gọi **Claude Opus 5.5** (`Escalation`) để phân tích nguyên nhân gốc rễ hoặc tạm khóa task đó (`BLOCKED`) để không làm nghẽn các nhánh khác. Chỉ escalate bằng Opus khi còn quota; nếu quota Opus thấp/sắp cạn thì dùng **Sonnet 5.5** + chủ dự án duyệt tay cho task `critical`.

---

## 2. Sơ đồ phân bổ vai trò & Model (Tối ưu cho chạy treo máy 24/7)

| Vai trò hệ thống | Tiến trình / Runtime | Model chỉ định | Cơ chế hoạt động & Giới hạn an toàn |
| :--- | :--- | :--- | :--- |
| **`architect` (Planner & Final Audit)** | Claude Code CLI (On-demand) | `claude-opus-5-5` | Chạy 1 lần đầu để lập DAG `plan.json` và 1 lần cuối cùng khi 100% task trong `plan.json` đã merge vào `dev`. |
| **`orchestrator` (Master Controller)** | Claude Code CLI (Daemon/Loop) | `claude-sonnet-5-5` | Đọc trạng thái `plan.json`, tạo/xóa `git worktree`, gọi subprocess `opencode run`, xử lý git merge. Giới hạn sleep/poll mỗi 30s để không đốt token rỗng. |
| **`worker_pool` (2–3 Subprocesses)** | OpenCode CLI (`opencode run`) | `deepseek-flash` — xem quy tắc chọn nguồn ở **mục 2.1** | Mỗi worker bị cô lập trong 1 `git worktree` và 1 thư mục biến môi trường riêng. Tự động reset session sau mỗi task để giữ cache. |
| **`gate_reviewer_1` (Kiểm duyệt logic sơ bộ)** | OpenCode CLI (`opencode run`) | `deepseek/deepseek-v4-pro` (hoặc `opencode-go/deepseek-v4-pro` nếu có Go / `glm-5.3`) | Chạy ngay sau khi `npm test` / `pytest` pass. Kiểm tra xem code có đáp ứng đủ Acceptance Criteria trong `plan.json` không. |
| **`gate_reviewer_2` (Chốt hạ Diff)** | Claude Code CLI (Subprocess) | `claude-sonnet-5-5` | Chỉ nhận input từ lệnh `git diff dev...task-branch`. Trả về JSON `{ "status": "APPROVED" | "CHANGES_REQUESTED", "comments": "..." }`. |
| **`emergency_escalator` (Gỡ kẹt)** | Claude Code CLI (Subprocess) | `claude-opus-5-5` | Chỉ kích hoạt khi task đã qua vòng review thứ 2 mà vẫn chưa pass (trước khi chạm trần 3 vòng) hoặc task gắn cờ `risk: critical`. |

> **Nếu dùng Claude Code gói $20 (Pro):** (a) Opus 5.5 vẫn dùng được nhưng **quota thấp** — chỉ giữ Opus cho `architect` (1 lần đầu + 1 lần cuối) và `emergency_escalator` khi task thật sự critical; nếu quota sắp cạn thì hạ các vai này xuống `claude-sonnet-5-5` + chủ dự án duyệt tay. (b) **Không** để `orchestrator` là LLM poll 24/7 — vòng lặp chính phải là **script xác định**, chỉ gọi Sonnet khi có sự kiện/quyết định.

### 2.1 Quy tắc chọn nguồn cho `deepseek-flash` (áp dụng cho `worker_pool` và mọi Agent dùng Flash)

Trước khi sinh `auto_orchestrator.py`/`profile.json`, script phải kiểm tra xem máy chạy **có OpenCode Go** hay không (chạy `opencode models` và tìm provider `opencode-go`). Sau đó áp dụng đúng thứ tự sau, **không tự ý đảo ngược**:

| Tình huống | Model chính (primary) | Fallback tự động | Ghi chú |
| :--- | :--- | :--- | :--- |
| **CÓ OpenCode Go** | `opencode-go/deepseek-v4.1-flash` | `deepseek/deepseek-flash` (DeepSeek API chính chủ) | Ưu tiên dùng hạn mức của gói. Khi gặp `429 Rate Limit` / `503` / hết hạn mức → tự động chuyển sang API cho phần còn lại của phiên chạy. |
| **KHÔNG có OpenCode Go** | `deepseek/deepseek-flash` | Không cần (hoặc model Claude nếu có) | Dùng thẳng DeepSeek API, bỏ hẳn provider `opencode-go` khỏi cấu hình để tránh lỗi "provider not found". Cần biến môi trường `DEEPSEEK_API_KEY`. |

**Cách cấu hình:**

- **Có OpenCode Go:** đặt `worker_pool` model = `opencode-go/deepseek-v4.1-flash`, cấu hình fallback `deepseek/deepseek-flash` trong `opencode.json`/`profile.json`. Chỉ bắt mã lỗi `429`, `503` hoặc lỗi hết hạn mức để fallback; **không** fallback khi lỗi code/logic (để Worker tự sửa và tránh đốt tiền vô ích).
- **Không có OpenCode Go:** đặt `worker_pool` model = `deepseek/deepseek-flash` và **không** khai báo provider `opencode-go`. Xóa cấu hình `opencode-go` còn sót trước khi chạy.
- Trong `auto_orchestrator.py`, log rõ nguồn đang dùng (`opencode-go` hay `deepseek-api`) và số lần đã fallback để dễ kiểm tra khi chạy xuyên đêm.
- Chạy thử `opencode run --model <model> "ping"` để xác nhận model resolve được trước khi spawn hàng loạt Worker.

---

## 3. Cơ chế tự bảo vệ khi không có người giám sát (Guardrails)

Vì không có giao diện Orca để con người theo dõi trực tiếp, bắt buộc phải cấu hình 4 chốt an toàn sau trong script điều phối:

1. **Ngắt mạch vòng lặp vô hạn (Circuit Breaker):**
   - Mỗi task chỉ được phép chạy tối đa **25 tool calls** hoặc **3 vòng review**. Nếu vượt quá, Orchestrator tự động đánh dấu `BLOCKED`, lưu log ra `reports/blocked_tasks.md` và chuyển sang task kế tiếp thay vì để Agent tự sửa qua lại đốt sạch tiền API lúc nửa đêm.
2. **Định tuyến ưu tiên giờ thấp điểm (Off-Peak Scheduler):**
   - Nếu chạy lượng batch lớn qua DeepSeek API trực tiếp, cấu hình scheduler đẩy các task nặng (refactor, viết bộ unit test lớn) vào khung **17:00 – 08:00 giờ VN** và cuối tuần để hưởng mức giảm giá **50%** của DeepSeek.
3. **Tự động chuyển mạch Provider (Auto-Failover):**
   - Áp dụng theo **mục 2.1**. Nếu **có OpenCode Go**, dùng `opencode-go/deepseek-v4.1-flash` làm primary; bắt mã lỗi HTTP `429` hoặc `503` để tự động chuyển hướng sang `deepseek/deepseek-flash` từ **DeepSeek API chính chủ** trong suốt phần còn lại của phiên chạy. Nếu **không có OpenCode Go**, dùng thẳng `deepseek/deepseek-flash` từ DeepSeek API và không khai báo provider `opencode-go`.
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
| Hết tiền, chưa nạp được | Task `low/medium`: chuyển `deepseek-v4.1-flash-free` (provider `opencode`) **ở ranh giới task**; task `high/critical`: **BLOCKED** chờ nạp |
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
   - `architect` & `emergency_escalator`: `claude-opus-5-5` — gói $20 vẫn có Opus nhưng quota thấp, chỉ dùng cho lần lập plan/nghiệm thu và task thật critical; nếu sắp cạn quota thì dùng `claude-sonnet-5-5` + chủ dự án duyệt tay
   - `orchestrator` & `gate_reviewer_2`: `claude-sonnet-5-5` (vòng lặp chính là script; chỉ gọi Sonnet khi cần quyết định)
   - `worker_pool`: `deepseek-flash` theo mục 2.1 — nếu có OpenCode Go thì primary `opencode-go/deepseek-v4.1-flash` + fallback tự động `deepseek/deepseek-flash` (DeepSeek API) khi bị `429/503`/hết hạn mức; nếu không có OpenCode Go thì dùng thẳng `deepseek/deepseek-flash` và không khai báo provider `opencode-go`.
   - `gate_reviewer_1`: `deepseek/deepseek-v4-pro` (hoặc `opencode-go/deepseek-v4-pro` nếu có Go)
3. Sinh script điều phối tự động (`scripts/auto_orchestrator.py`) tích hợp sẵn: tự tạo git worktree, chạy worker song song, kiểm tra test runner, chạy 2 tầng review qua `git diff`, tự động merge khi APPROVED và ngắt mạch (Circuit Breaker) nếu fail quá 3 vòng. Bắt buộc thêm **pre-flight balance check** (dừng nếu số dư DeepSeek < $5 hoặc thấp hơn `số task × $0.7 + $1`), **log chi phí từng task**, và **cấm tự chuyển Sonnet khi chỉ hết số dư** (đánh dấu BLOCKED và báo chủ dự án; task low/medium có thể dùng `deepseek-v4.1-flash-free` ở ranh giới task).
4. Xuất lệnh CLI duy nhất để tôi kích hoạt toàn bộ hệ thống chạy tự động sau khi duyệt kế hoạch.
```

---

## 5. Lệnh khôi phục tự động (Headless Recovery)

Khi mở lại terminal sau sự cố ngắt quãng, chạy thẳng lệnh sau với **Claude Sonnet 5.5**:

```text
Đọc AGENTS.md và .agent-team/state/. Kiểm tra các git worktree đang dang dở, đối chiếu với plan.json và lịch sử git log nhánh dev. Dọn dẹp các tiến trình zombie, cập nhật lại trạng thái các task chưa merge về PENDING và tiếp tục chạy vòng lặp điều phối tự động.
Nếu dừng vì DeepSeek hết số dư: nạp thêm và chạy tiếp bằng `deepseek-flash`, không tự chuyển sang Sonnet. Nếu chưa nạp được, task low/medium dùng `deepseek-v4.1-flash-free` ở ranh giới task, task high/critical để BLOCKED. Trước khi chạy lại, kiểm tra số dư tối thiểu $5, log chi phí các task vừa chạy và báo tôi nếu có task vượt ~$1.
```