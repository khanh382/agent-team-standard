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
| **`coder` (Dev 1 BE, Dev 2 FE, Dev 3 Độc lập)** | **OpenCode** (`deepseek-flash`) — xem quy tắc chọn nguồn ở **mục 2.1** | **OpenCode Go** (nếu có) + **DeepSeek API** (fallback, hoặc dùng thẳng nếu không có OpenCode Go) | Chạy trên **3 `git worktree` riêng biệt** để bảo toàn Prompt Cache. Bắt buộc tự chạy `lint / typecheck / unit test` pass mới được đẩy lên Review. |
| **`reviewer` (Reviewer chính)** | **Claude Code** (`claude-sonnet-5-5`) | Claude Code Subscription | Chỉ nhận `git diff` + `spec` (không đọc lịch sử chat của Worker) để review độc lập. |
| **`reviewer_by_risk` (`high`/`critical`) & `bug_analyzer`** | **Claude Code** (`claude-opus-5-5`) | Claude Code Subscription | Chỉ kích hoạt cho task bảo mật/thanh toán/migration hoặc khi Worker + Sonnet sửa **quá 2 vòng** không xong. |

> **Nếu dùng Claude Code gói $20 (Pro):** Opus 5.5 vẫn dùng được nhưng **quota thấp**, nên chỉ giữ Opus cho việc ít lượt: `leader` (kiến trúc đầu đợt + nghiệm thu cuối đợt) và `reviewer_by_risk` high/critical. Mọi vòng lặp/điều phối dùng `claude-sonnet-5-5`. Nếu quota Opus sắp cạn: hạ high/critical xuống Sonnet + chủ dự án duyệt tay. Không dùng Opus cho `leader_execution` hay bất kỳ tác vụ lặp.

### 2.1 Quy tắc chọn nguồn cho `deepseek-flash` (áp dụng cho mọi Agent dùng Flash)

Trước khi cấu hình `profile.json`, Leader phải kiểm tra xem tài khoản/máy đó **có OpenCode Go** hay không (chạy `opencode models` và tìm provider `opencode-go`). Sau đó áp dụng đúng thứ tự sau, **không tự ý đảo ngược**:

| Tình huống | Model chính (primary) | Fallback tự động | Ghi chú |
| :--- | :--- | :--- | :--- |
| **CÓ OpenCode Go** | `opencode-go/deepseek-v4.1-flash` | `deepseek/deepseek-flash` (DeepSeek API chính chủ) | Ưu tiên dùng hạn mức của gói. Khi gặp `429 Rate Limit` / `503` / hết hạn mức → tự động chuyển sang API để không đứt luồng. |
| **KHÔNG có OpenCode Go** | `deepseek/deepseek-flash` | Không cần (hoặc model Claude nếu có) | Dùng thẳng DeepSeek API, bỏ hẳn provider `opencode-go` khỏi cấu hình để tránh lỗi "provider not found". Cần biến môi trường `DEEPSEEK_API_KEY`. |

**Cách cấu hình:**

- **Có OpenCode Go:** đặt `team.roles.coder.model = "opencode-go/deepseek-v4.1-flash"` và khai báo fallback `"deepseek/deepseek-flash"` trong `opencode.json`/`profile.json`. Chỉ bật fallback cho đúng mã lỗi `429`, `503` hoặc lỗi hết hạn mức; **không** fallback khi lỗi code/logic (để Worker tự sửa).
- **Không có OpenCode Go:** đặt `team.roles.coder.model = "deepseek/deepseek-flash"` và **không** khai báo provider `opencode-go`. Nếu cấu hình cũ còn sót `opencode-go`, xóa trước khi chạy để tránh lỗi khởi tạo model.
- Sau khi đổi cấu hình, chạy thử `opencode run --model <model> "ping"` để xác nhận model resolve được trước khi dispatch Worker.

---

## 3. Quy tắc tối ưu chi phí & bảo toàn Quota (Bắt buộc tuân thủ)

1. **Chốt chặn kỹ thuật (Deterministic Gate):** Orca/script phải chạy `test`, `lint`, `build` tự động. Code chưa pass test cục bộ thì cấm gọi AI Reviewer.
2. **Cô lập `git worktree` & Context:** Mỗi Coder chạy trên một worktree độc lập và tự động `compact/reset` phiên làm việc sau mỗi sub-task (20–25 turns) để giữ tỷ lệ Prompt Cache đạt 95–98% (giảm 50% tiền DeepSeek Flash).
3. **Chỉ gửi `git diff` cho Claude Reviewer:** Khi gọi Sonnet/Opus review, chỉ truyền `Task Spec` + `git diff`. Cấm nạp toàn bộ log hội thoại dài của DeepSeek Flash vào Claude.
4. **Cơ chế Fallback cho OpenCode:** Áp dụng theo **mục 2.1**. Nếu **có OpenCode Go**, ưu tiên `opencode-go/deepseek-v4.1-flash`; khi gặp `429 Rate Limit` / `503` / hết hạn mức thì **tự động fallback** sang `deepseek/deepseek-flash` từ **DeepSeek API chính chủ** để không đứt luồng. Nếu **không có OpenCode Go**, dùng thẳng `deepseek/deepseek-flash` từ DeepSeek API, không khai báo provider `opencode-go`.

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
| Hết tiền, chưa nạp được | Task `low/medium`: chuyển `deepseek-v4.1-flash-free` (provider `opencode`) **ở ranh giới task**; task `high/critical`: **BLOCKED** chờ nạp |
| Mọi trường hợp | **Không tự chuyển Sonnet** vì cạn ví |

5. **Free model chỉ là van xả:** rate limit/context thấp hơn, độ ổn định không đảm bảo, và free tier có thể dùng dữ liệu để cải thiện model → **không gửi code nhạy cảm/bí mật**, chỉ dùng cho `low/medium`.
6. **Ngưỡng bất thường:** nếu chi phí **> ~$1/task** hoặc toàn dự án 28 task **> ~$15**, kiểm tra context/review rounds/cache trước khi đổi provider — gần như luôn là lỗi điều phối, không phải giá model.
7. **Giờ thấp điểm:** đẩy task nặng (refactor, viết test lớn) vào **17:00–08:00** và cuối tuần để hưởng giảm giá ~50% của DeepSeek API.

---

## 4. Prompt mẫu giao việc cho Leader (Dùng ở Bước 2)

Copy đoạn prompt dưới đây khi mở **Claude Opus 5.5** ở Bước 2 (gói $20 vẫn dùng Opus cho bước này; chỉ hạ xuống **Sonnet 5.5** khi quota Opus sắp cạn) để tự động sinh cấu hình chuẩn:

```text
Đọc docs/project/ (requirements, architecture) và AGENT_MODEL_ALLOCATION_GUIDE_ORCA.md.
Hãy lập Plan chi tiết, chia nhỏ các Task độc lập theo từng git worktree và tạo cấu hình phân bổ model vào .agent-team/project/profile.json theo đúng quy tắc trong hướng dẫn:
1. Gán `leader` (Discovery/Architect/Final Review) dùng `claude-opus-5-5` — gói $20 vẫn có Opus nhưng quota thấp, nên chỉ dùng cho bước kiến trúc/nghiệm thu; nếu sắp cạn quota thì dùng `claude-sonnet-5-5`. `leader_execution` (vòng điều phối) luôn dùng `claude-sonnet-5-5`.
2. Toàn bộ Coder (Backend, Frontend, Task độc lập) dùng `deepseek-flash` qua OpenCode theo đúng mục 2.1: **nếu có OpenCode Go** thì đặt primary `opencode-go/deepseek-v4.1-flash` và bật fallback tự động sang `deepseek/deepseek-flash` (DeepSeek API) khi bị `429/503`/hết hạn mức; **nếu không có OpenCode Go** thì dùng thẳng `deepseek/deepseek-flash` từ DeepSeek API và không khai báo provider `opencode-go`.
3. Gắn nhãn `risk` (low/medium/high/critical) cho từng task: task low/medium dùng `claude-sonnet-5-5` review `git diff`; chỉ task high/critical mới gọi `claude-opus-5-5` (nếu quota Opus sắp cạn: Sonnet + chủ dự án duyệt tay).
4. Kiểm tra ID model thực tế qua `opencode models` và `orca agent installed`; kiểm tra số dư DeepSeek API (tối thiểu $5 + auto-recharge dưới $1, khuyến nghị $1.5) trước khi chạy. Xuất báo cáo tóm tắt phân bổ để tôi duyệt trước khi chạy.
```

---

## 5. Prompt khôi phục khi bị ngắt giữa chừng (Recovery)

*(Chỉ sử dụng khi hệ thống dừng do hết credit, chạm rate limit hoặc sập mạng)*

```text
Tiếp tục dự án. Đọc AGENTS.md, chạy doctor và report, làm theo .agent-team/workflows/recovery.md.
Worker dừng vì provider hết credit/chạm rate limit; tôi đã nạp tiền (hoặc đã bật fallback/đổi model trong profile.json).
Nếu chỉ thiếu số dư DeepSeek: nạp thêm và tiếp tục chạy bằng `deepseek-flash`, không tự chuyển sang Sonnet. Nếu chưa nạp được, task `low/medium` dùng `deepseek-v4.1-flash-free` ở ranh giới task, task `high/critical` để BLOCKED chờ nạp. Ghi lý do vào events.jsonl.
Đối chiếu sổ task với Orca và PR trên GitHub, báo tôi tình trạng từng task, rồi mới dispatch lại.
```