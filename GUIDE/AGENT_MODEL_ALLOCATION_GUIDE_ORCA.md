# AGENT MODEL ALLOCATION GUIDE — ORCA MANAGED (v4)

Hướng dẫn phân bổ Agent/Model tối ưu cho luồng làm việc **Orca Desktop + Multi-Agent**, thiết kế để giảm **~70% tiêu thụ pool tuần của Claude Code** và tối ưu chi phí **DeepSeek Flash** khi chạy các đợt task nặng.

> Đây là **profile phân bổ model** cho Orca. Chính sách chung (kích thước task, review, ngân sách, Git/CI) theo `UNIVERSAL EXECUTION & COST OPTIMIZATION GUIDE.md`; khi hai file mâu thuẫn, file UNIVERSAL thắng.

---

## 1. Quy trình vận hành chuẩn 4 bước (Workflow trên Orca)

- **Bước 1 (Khởi tạo):** Mở **Orca Desktop**, chọn dự án và đảm bảo các nhánh `git worktree` sẵn sàng.
- **Bước 2 (Lập kế hoạch - Planning):**
  - Mở 1 Agent **Claude Code** chọn model **Claude Opus 5.5** (`claude-opus-5-5`) — gói $20 vẫn có Opus nhưng hạn mức thấp, chỉ dùng cho bước kiến trúc này; nếu sắp cạn quota thì dùng Sonnet (xem ghi chú ở mục 2).
  - Gửi yêu cầu kèm file này để Opus phân tích kiến trúc, chia nhỏ Task, gán độ rủi ro (`risk`) và xuất cấu hình vào `.agent-team/project/profile.json` cùng kế hoạch `plan.json`.
- **Bước 3 (Kích hoạt thực thi - Execution):**
  - **Nên mở Agent nào?** Mở **Claude Code** với model **Claude Sonnet 5.5** (`claude-sonnet-5-5`) — *hoặc gõ `/model claude-sonnet-5-5` ngay trên phiên cũ để hạ cấp từ Opus xuống Sonnet nhằm tiết kiệm 5 lần quota tuần*.
  - Nhập lệnh kích hoạt:
    > *"Đọc file AGENTS.md, profile.json và tài liệu liên quan. Hãy triển khai dự án này theo Plan đã duyệt."*
- **Bước 4 (Điều phối & Giám sát):**
  - Agent `leader_execution` (Sonnet 5.5) tự động giao việc cho các Worker chạy qua **OpenCode**, Orca quản lý worktree/trạng thái trực quan để chủ dự án theo dõi và duyệt UI/PR.

---

## 2. Sơ đồ phân bổ vai trò & Model (Tối ưu ngân sách)

| Vai trò (`team.roles`) | Runtime & Model mặc định | Nguồn cấp / Gói cước | Nhiệm vụ & Quy tắc kích hoạt |
| :--- | :--- | :--- | :--- |
| **`leader` (Architect)** | **Claude Code** (`claude-opus-5-5`) | Claude Code Subscription | **Chỉ chạy 2 lần mỗi đợt:**<br>1. Đầu đợt: Thiết kế kiến trúc, DB/API contract, chia task.<br>2. Cuối đợt: Nghiệm thu tổng thể (`Final Architect`) trước khi merge nhánh chính. |
| **`leader_execution` (Team Leader)** | **Claude Code** (`claude-sonnet-5-5`) | Claude Code Subscription | Điều phối luồng chạy trên Orca, đọc báo cáo, xử lý conflict nhẹ và merge PR. **Tuyệt đối không dùng Opus ở vòng lặp này.** |
| **`designer` (UI/UX)** | **Claude Code** (`claude-sonnet-5-5`) | Claude Code Subscription | Tạo design tokens, component nền, trang mẫu và `ui-guide.md`. Chủ dự án duyệt bằng mắt trên Orca trước khi giao Coder ghép trang. |
| **`coder` (Dev 1 BE, Dev 2 FE, Dev 3 Độc lập)** | **OpenCode** (`deepseek-flash`) — xem quy tắc chọn nguồn ở **mục 2.1–2.3** | **OpenCode Go** (nếu có) + **DeepSeek API** (fallback, hoặc dùng thẳng nếu không có OpenCode Go) | Chạy trên **3 `git worktree` riêng biệt** để bảo toàn Prompt Cache. Bắt buộc tự chạy `lint / typecheck / unit test` pass mới được đẩy lên Review. |
| **`reviewer` (Reviewer chính)** | **Claude Code** (`claude-sonnet-5-5`) | Claude Code Subscription | Chỉ nhận `git diff` + `spec` (không đọc lịch sử chat của Worker) để review độc lập. |
| **`reviewer_by_risk`** | **Claude Code** — `high`: `claude-sonnet-5-5`; `critical`: `claude-opus-5-5` | Claude Code Subscription | `critical` (bảo mật/thanh toán/migration) mới dùng Opus ở vòng review đầu. `high` dùng Sonnet; chỉ lên Opus khi escalate (Worker sửa **quá 2 vòng** không xong). |
| **`bug_analyzer`** | **Claude Code** (`claude-sonnet-5-5`; `claude-opus-5-5` khi task `critical` và còn quota) | Claude Code Subscription | Chỉ kích hoạt khi Worker sửa **quá 2 vòng** không xong hoặc task bảo mật/thanh toán/migration. Phân tích nguyên nhân gốc rồi giao lại Coder (DeepSeek Flash); **không tự viết code**. Không dùng DeepSeek cho vai này để giữ góc nhìn khác họ với Coder. |

> **Nếu dùng Claude Code gói $20 (Pro):** Opus 5.5 vẫn dùng được nhưng **quota thấp**, nên chỉ giữ Opus cho việc ít lượt: `leader` (kiến trúc đầu đợt + nghiệm thu cuối đợt), `reviewer_by_risk` critical và `bug_analyzer` khi task critical. Mọi vòng lặp/điều phối, review `high` và `bug_analyzer` thường dùng `claude-sonnet-5-5`. Nếu quota Opus sắp cạn: hạ critical xuống Sonnet + chủ dự án duyệt tay. **Sonnet/Opus không viết code**: Coder luôn là DeepSeek Flash. Không dùng Opus cho `leader_execution` hay bất kỳ tác vụ lặp.

### 2.1 Quy tắc chọn nguồn cho `deepseek-flash` (áp dụng cho mọi Agent dùng Flash)

Trước khi cấu hình `profile.json`, Leader phải kiểm tra xem tài khoản/máy đó **có OpenCode Go** hay không (chạy `opencode models` và tìm provider `opencode-go`). Sau đó áp dụng đúng thứ tự sau, **không tự ý đảo ngược**:

> **Ngoại lệ duy nhất:** *định tuyến theo giờ/quota* ở **mục 2.2** — chỉ áp cho **task mới**, phải là policy đã duyệt trong `profile.json`, và không bao giờ đổi provider giữa task. Mọi thay đổi provider *trong lúc chạy* thuộc **mục 2.3 (fallback sự cố)**, không phải quyền tuỳ ý của Worker/Leader.

| Tình huống | Model chính (primary) | Fallback tự động | Ghi chú |
| :--- | :--- | :--- | :--- |
| **CÓ OpenCode Go** | `opencode-go/deepseek-v4.1-flash` | `deepseek/deepseek-flash` (DeepSeek API chính chủ) | Ưu tiên dùng hạn mức của gói. Khi gặp `429 Rate Limit` / `503` / hết hạn mức → tự động chuyển sang API để không đứt luồng. |
| **KHÔNG có OpenCode Go** | `deepseek/deepseek-flash` | Không cần (hoặc model Claude nếu có) | Dùng thẳng DeepSeek API, bỏ hẳn provider `opencode-go` khỏi cấu hình để tránh lỗi "provider not found". Cần biến môi trường `DEEPSEEK_API_KEY`. |

**Cách cấu hình:**

- **Có OpenCode Go:** đặt `team.roles.coder.model = "opencode-go/deepseek-v4.1-flash"` và khai báo fallback `"deepseek/deepseek-flash"` trong `opencode.json`/`profile.json`. Chỉ bật fallback cho đúng mã lỗi `429`, `503` hoặc lỗi hết hạn mức; **không** fallback khi lỗi code/logic (để Worker tự sửa).
- **Không có OpenCode Go:** đặt `team.roles.coder.model = "deepseek/deepseek-flash"` và **không** khai báo provider `opencode-go`. Nếu cấu hình cũ còn sót `opencode-go`, xóa trước khi chạy để tránh lỗi khởi tạo model.
- Sau khi đổi cấu hình, chạy thử `opencode run --model <model> "ping"` để xác nhận model resolve được trước khi dispatch Worker. **Chỉ thấy `opencode-go` trong `opencode models` là chưa đủ**: nếu ping báo lỗi region (ví dụ "hosted outside Europe and the United States… Select Global"), chủ dự án phải tự quyết định bật **Global** trong cài đặt Privacy của OpenCode (code có thể được xử lý ngoài EU/US). Chưa bật hoặc không đồng ý thì coi như **KHÔNG có OpenCode Go** và dùng thẳng `deepseek/deepseek-flash`.

### 2.2 Định tuyến provider theo giờ & quota (chỉ áp cho task mới)

**Routing ≠ Fallback.** Routing là quyết định **trước khi task bắt đầu** (dựa trên policy); fallback là phản ứng **sự cố trong task** (mục 2.3). Không trộn hai cơ chế.

**Thứ tự ưu tiên khi các tiêu chí xung đột:**

```text
Đúng việc / test pass  >  Không đứt luồng (giữ provider + cache trong task)  >  Rẻ
Trong "rẻ":  cache (~30×)  >  chọn model  >  chọn nguồn  >  chọn giờ (2×)
```

Không bao giờ hy sinh cache hay đổi provider giữa task để bắt giá off-peak. **Giờ là biến số nhỏ nhất.**

**Mặc định: `opencode-go/deepseek-v4.1-flash` mọi giờ.** Chỉ lệch mặc định theo bảng sau, và **chỉ cho task mới** (task chưa có lượt gọi model đầu tiên). Task đang chạy giữ nguyên provider tới hết task, kể cả khi qua ranh giới giờ; muốn rẻ hơn thì **lên lịch** cho task bắt đầu ở off-peak, không cắt/khởi động lại task.

| Go còn | Ngày tới reset | Hành động |
| :--- | :--- | :--- |
| **> 30%** | bất kỳ | **Go** mọi giờ, không xét giá |
| **≤ 30%** | **> 3 ngày** | Peak / tương tác / `high`+`critical` → **Go**; task nặng hoặc batch ở off-peak → **DeepSeek API** (chỉ khi số dư ≥ $1.5) |
| **≤ 30%** | **≤ 3 ngày** | **Go** mọi giờ — xả hết trước reset |
| **= 0** | — | **DeepSeek API** nếu số dư ≥ $1.5; dưới sàn → nạp; chưa nạp được → thang ở mục 3.1 |

**Quy tắc phụ:**

- Quota Go là **use-it-or-lose-it**: mục tiêu là dùng hết **sát ngày reset**, không phải giữ lại; nhưng không để cạn giữa chu kỳ (cạn sớm = buộc trả giá peak bằng API).
- **Sàn API $1.5:** dưới mức này thì cảnh báo + nạp và **không start batch mới**; không bao giờ chạy API xuống ~$0 rồi mới xử lý. Số dư API là trạng thái runtime, **không** ghi vào `profile.json`.
- Peak/off-peak **chỉ áp cho DeepSeek API**, không áp cho `opencode-go` (gói trả phí phẳng).
- Không ping-pong: đã theo nhánh nào thì giữ tới hết task; **task kế tiếp** mới tính lại.

**Nơi lưu cấu hình:** giá trị mặc định nằm trong guide này; project override **tối thiểu, optional** ở `profile.json` (`team.provider_routing` — thiếu field thì dùng default, không lỗi); trạng thái runtime (quota còn lại, ngày reset, số dư) ở `.agent-team/state/provider_state.json` (đã gitignore).

### 2.3 Fallback (xử lý sự cố) — danh sách lỗi đóng

Fallback **chỉ** kích hoạt bởi lỗi hạ tầng, do runtime/script bắt — **không phải do model tự quyết**:

- `429`, `503`, `5xx` từ provider, timeout hoặc lỗi mạng, **hết quota** OpenCode Go, **hết số dư** DeepSeek API, lỗi auth của provider đang dùng.

**Không** phải lý do fallback: model trả lời kém, test/review fail, context overflow (compact hoặc retry cùng provider), "thử model khác", "giờ này rẻ hơn", "hết tiền nên đổi model".

**Quy tắc:**

1. **Một chiều trong task:** đã fallback sang API thì ở API tới hết task (tránh flapping và mất cache liên tục); task sau mới xét lại theo mục 2.2.
2. **Thang đúng thứ tự:** `Go → DeepSeek API → deepseek-v4.1-flash-free (chỉ low/medium, ở ranh giới task) → BLOCKED (high/critical)`. Hết số dư API giữa task thì **quay về Go nếu còn quota** là fallback hợp lệ.
3. **Ghi log:** `from → to`, reason code, thời điểm, SHA hiện tại, `fallback_count`; kèm handoff ngắn (trạng thái, diff, bước còn lại) và lưu ý **lượt gọi đầu ở nguồn mới mất prompt cache**.
4. **Không tự chuyển Sonnet** vì cạn quota/số dư. Chỉ đổi khi chủ dự án đồng ý, ghi lý do vào `events.jsonl`.

#### Đổi nguồn có giữ ngữ cảnh không?

Ngữ cảnh thuộc **session OpenCode**, không thuộc model và không thuộc Orca.

- **Giữ ngữ cảnh:** chạy lại **đúng session** với model khác, cùng `git worktree`:
  `opencode run --session <ses_id> --model deepseek/deepseek-flash`
  Model mới đọc lại toàn bộ lịch sử, tool call/output, file đã đọc và plan. Chỉ **mất prompt cache ở lượt đầu** (cache-miss toàn bộ).
- **Mất ngữ cảnh:** chạy `opencode run` mới **không** `--session`, mở worker/dispatch mới, hoặc mở Orca chat mới. Khi đó **bắt buộc handoff**: trạng thái task + `git diff`/SHA + finding còn mở + bước còn lại.
- **Orca chat** không đổi model giữa chat được (`orca agent send` chỉ gửi text; `--model` chỉ áp lúc `orca agent launch`). Muốn đổi nguồn mà giữ ngữ cảnh → dùng **terminal surface** và `--session`.
- Ưu tiên **cùng family** (`opencode-go/deepseek-v4.1-flash` ↔ `deepseek/deepseek-flash`) để không lệch format tool call; tránh nhảy sang model có context window nhỏ hơn (dễ compact, mất chi tiết); đổi ở **ranh giới lượt**, không replay prompt đã gửi. Cú pháp theo OpenCode v2.4.x — kiểm tra `opencode run --help` nếu nâng version.

---

## 3. Quy tắc tối ưu chi phí & bảo toàn Quota (Bắt buộc tuân thủ)

1. **Chốt chặn kỹ thuật (Deterministic Gate):** Orca/script phải chạy `test`, `lint`, `build` tự động. Code chưa pass test cục bộ thì cấm gọi AI Reviewer.
2. **Cô lập `git worktree` & Context:** Mỗi Coder chạy trên một worktree độc lập và tự động `compact/reset` phiên làm việc sau mỗi sub-task (20–25 turns) để giữ tỷ lệ Prompt Cache đạt 95–98% (giảm 50% tiền DeepSeek Flash).
3. **Chỉ gửi `git diff` cho Claude Reviewer:** Khi gọi Sonnet/Opus review, chỉ truyền `Task Spec` + `git diff`. Cấm nạp toàn bộ log hội thoại dài của DeepSeek Flash vào Claude.
4. **Định tuyến & Fallback cho OpenCode:** mặc định và thứ tự chọn nguồn theo **mục 2.1**; định tuyến theo giờ/quota **chỉ cho task mới** theo **mục 2.2**; fallback **chỉ** theo danh sách lỗi đóng ở **mục 2.3**. Nếu **có OpenCode Go**, ưu tiên `opencode-go/deepseek-v4.1-flash`; khi `429`/`503`/hết hạn mức thì fallback sang `deepseek/deepseek-flash` (DeepSeek API) một chiều tới hết task. Nếu **không có OpenCode Go**, dùng thẳng `deepseek/deepseek-flash`, không khai báo provider `opencode-go`.

### 3.1 Ngân sách DeepSeek & chống cạn số dư (bắt buộc)

Chi phí tham chiếu: **~$0.20/task**, 28 task **≈ $5–7**. Rủi ro chính là **cạn số dư giữa đợt** rồi buộc chuyển sang Claude Sonnet.

1. **Luôn giữ buffer:** số dư tối thiểu **$5**; bật auto-recharge khi dưới **$1** (khuyến nghị **$1.5** nếu hay chạy batch); đặt cảnh báo 70%/90% hạn mức tháng của DeepSeek.
2. **Pre-flight theo batch:** trước khi dispatch một đợt, kiểm tra số dư **≥ (số task × $0.7) + $1**. Không đủ thì **dừng nhận task mới**, không chạy cầm chừng với số dư sát 0.
3. **Không đổi model chỉ vì cạn ví:** khi DeepSeek hết số dư, việc đúng là **nạp tiền và chạy tiếp bằng DeepSeek**. Chỉ chuyển Sonnet khi chủ dự án đồng ý; ghi rõ lý do vào `events.jsonl` (ví dụ: `"DeepSeek hết số dư → đã nạp, tiếp tục Flash"`).
4. **Thang fallback khi hết tiền (đúng thứ tự):**

| Tình huống | Hành động |
| :--- | :--- |
| Còn tiền | DeepSeek API trả phí |
| Sắp hết (< $1.5) | Cảnh báo + nạp; **không start batch mới** |
| Hết tiền giữa task, Go còn quota | Quay về `opencode-go/deepseek-v4.1-flash` (fallback hợp lệ theo mục 2.3), ghi event |
| Hết tiền, chưa nạp được, Go hết quota | Task `low/medium`: chuyển `deepseek-v4.1-flash-free` (provider `opencode`) **ở ranh giới task**; task `high/critical`: **BLOCKED** chờ nạp |
| Mọi trường hợp | **Không tự chuyển Sonnet** vì cạn ví |

5. **Free model chỉ là van xả:** rate limit/context thấp hơn, độ ổn định không đảm bảo, và free tier có thể dùng dữ liệu để cải thiện model → **không gửi code nhạy cảm/bí mật**, chỉ dùng cho `low/medium`.
6. **Ngưỡng bất thường:** nếu chi phí **> ~$1/task** hoặc toàn dự án 28 task **> ~$15**, kiểm tra context/review rounds/cache trước khi đổi provider — gần như luôn là lỗi điều phối, không phải giá model.
7. **Giờ thấp điểm (chỉ áp cho DeepSeek API):** giá off-peak bằng **50% giá peak**. Theo bảng giá DeepSeek từ 16/08/2026, **peak = 08:00–11:00 và 13:00–17:00 (giờ VN), Thứ 2–Thứ 6** (UTC `01:00–04:00` và `06:00–10:00`, trừ ngày lễ TQ); **mọi khung còn lại + cuối tuần là off-peak**. Vì vậy đẩy task nặng (refactor, viết test lớn) ra **ngoài 08:00–11:00 và 13:00–17:00 ngày thường** — lưu ý khung **11:00–13:00** cũng là off-peak. Định tuyến theo giờ chỉ áp cho task mới (mục 2.2); kiểm tra lại bảng giá định kỳ vì DeepSeek đã đổi khung giờ ít nhất một lần.

---

## 4. Prompt mẫu giao việc cho Leader (Dùng ở Bước 2)

Copy đoạn prompt dưới đây khi mở **Claude Opus 5.5** ở Bước 2 (gói $20 vẫn dùng Opus cho bước này; chỉ hạ xuống **Sonnet 5.5** khi quota Opus sắp cạn) để tự động sinh cấu hình chuẩn:

```text
Đọc docs/project/ (requirements, architecture) và AGENT_MODEL_ALLOCATION_GUIDE_ORCA.md.
Hãy lập Plan chi tiết, chia nhỏ các Task độc lập theo từng git worktree và tạo cấu hình phân bổ model vào .agent-team/project/profile.json theo đúng quy tắc trong hướng dẫn:
1. Gán `leader` (Discovery/Architect/Final Review) dùng `claude-opus-5-5` — gói $20 vẫn có Opus nhưng quota thấp, nên chỉ dùng cho bước kiến trúc/nghiệm thu; nếu sắp cạn quota thì dùng `claude-sonnet-5-5`. `leader_execution` (vòng điều phối) luôn dùng `claude-sonnet-5-5`.
2. Toàn bộ Coder (Backend, Frontend, Task độc lập) dùng `deepseek-flash` qua OpenCode theo đúng mục 2.1: **nếu có OpenCode Go** thì đặt primary `opencode-go/deepseek-v4.1-flash` và bật fallback tự động sang `deepseek/deepseek-flash` (DeepSeek API) khi bị `429/503`/hết hạn mức; **nếu không có OpenCode Go** thì dùng thẳng `deepseek/deepseek-flash` từ DeepSeek API và không khai báo provider `opencode-go`.
   - Định tuyến theo giờ/quota (mục 2.2) chỉ áp cho **task mới**; ghi cấu hình vào `team.provider_routing` (optional, thiếu thì dùng default) và **không** đưa số dư/quota runtime vào `profile.json`.
   - Fallback (mục 2.3) chỉ theo danh sách lỗi đóng, một chiều trong task; thang `Go → API → free (low/medium) → BLOCKED`; **không tự chuyển Sonnet**.
3. Gắn nhãn `risk` (low/medium/high/critical) cho từng task; task chạm auth/phân quyền, tiền/thanh toán, migration hoặc bảo mật phải gắn `critical` (không để `high`): task low/medium dùng `claude-sonnet-5-5` review `git diff`; task `high` cũng dùng Sonnet; chỉ task `critical` mới gọi `claude-opus-5-5` ở vòng review đầu (nếu quota Opus sắp cạn: Sonnet + chủ dự án duyệt tay). `bug_analyzer` dùng `claude-sonnet-5-5` (Opus khi critical); Sonnet/Opus không viết code.
4. Kiểm tra ID model thực tế qua `opencode models` và `orca agent installed`; kiểm tra số dư DeepSeek API (tối thiểu $5 + auto-recharge dưới $1, khuyến nghị $1.5) trước khi chạy. Xuất báo cáo tóm tắt phân bổ để tôi duyệt trước khi chạy.
```

---

## 5. Prompt khôi phục khi bị ngắt giữa chừng (Recovery)

*(Chỉ sử dụng khi hệ thống dừng do hết credit, chạm rate limit hoặc sập mạng)*

```text
Tiếp tục dự án. Đọc AGENTS.md, chạy doctor và report, làm theo .agent-team/workflows/recovery.md.
Worker dừng vì provider hết credit/chạm rate limit; tôi đã nạp tiền (hoặc đã bật fallback/đổi model trong profile.json).
Nếu chỉ thiếu số dư DeepSeek: nạp thêm và tiếp tục chạy bằng `deepseek-flash`, không tự chuyển sang Sonnet. Nếu chưa nạp được: task `low/medium` dùng `deepseek-v4.1-flash-free` ở ranh giới task, task `high/critical` để BLOCKED chờ nạp; nếu OpenCode Go còn quota thì quay về `opencode-go/deepseek-v4.1-flash` (fallback hợp lệ). Task đang dở giữ nguyên provider tới hết task — chỉ task mới mới xét lại định tuyến theo mục 2.2. Ghi lý do vào events.jsonl.
Đối chiếu sổ task với Orca và PR trên GitHub, báo tôi tình trạng từng task, rồi mới dispatch lại.
```