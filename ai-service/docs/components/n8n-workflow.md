# Cấu hình n8n Workflow & Định tuyến Đa Kênh

Tài liệu này hướng dẫn chi tiết cách thiết lập luồng tự động hóa n8n để nhận dữ liệu từ chatbot LangGraph, lưu trữ vào Google Sheets và gửi thông báo trực tiếp đến một trong ba kênh: **Instagram**, **Facebook**, hoặc **Telegram** dựa trên lựa chọn của người dùng.

---

## 1. Yêu cầu chuẩn bị tài khoản & Credentials

Để chạy được toàn bộ luồng, bạn cần thiết lập kết nối trên n8n cho 3 nền tảng:

### A. Google Sheets
1. Tạo một trang tính mới đặt tên là `Personal Assistant Tasks`.
2. Định nghĩa các cột ở dòng đầu tiên (Row 1) chính xác như sau:
   - `Ngày tạo`
   - `Tên việc`
   - `Deadline`
   - `Độ ưu tiên`
   - `Ghi chú`
   - `Kênh thông báo`
   - `Trạng thái`
3. Trên giao diện n8n, thêm credentials **Google Sheets OAuth2 API** bằng cách đăng nhập vào tài khoản Google của bạn.

### B. Telegram Bot
1. Chat với `@BotFather` trên Telegram để tạo một Bot mới và nhận `Bot Token`.
2. Chat với `@userinfobot` để lấy `Chat ID` cá nhân của bạn.
3. Trên n8n, kết nối Telegram bằng `Bot Token` đã lấy.

### C. Instagram Direct Messages (Instagram Graph API)
Instagram DM API chạy thông qua nền tảng Meta Developer:
1. Chuyển tài khoản Instagram của bạn sang tài khoản **Professional / Business**.
2. Tạo một **Trang Facebook (Facebook Page)** và liên kết với tài khoản Instagram Business đó trong phần cài đặt trang.
3. Truy cập [Meta for Developers](https://developers.facebook.com/) tạo một App loại **Other / Business**.
4. Thêm sản phẩm **Messenger** hoặc **Instagram Graph API** vào App.
5. Tạo một **Page Access Token** bằng cách liên kết Trang Facebook đã tạo.
6. Lấy **Instagram User ID** (ID tài khoản Instagram của bạn).
7. Gửi một tin nhắn bất kỳ từ Instagram cá nhân của bạn đến tài khoản Instagram Business để kích hoạt cửa sổ hội thoại 24h.

### D. Facebook Messenger
Tương tự như Instagram, bạn lấy **Facebook Page Access Token** và **User PSID** (Page-Scoped ID) của tài khoản Facebook cá nhân của bạn.

---

## 2. Kiến trúc các Node trong n8n

Workflow bao gồm các khối kết nối như sau:

1. **Webhook Node (POST `/save-task`):**
   * Tiếp nhận thông tin JSON từ LangGraph: `task_name`, `deadline`, `priority`, `note`, `notification_channel`.

2. **Google Sheets Node (Append Row):**
   * Kết nối với bảng tính `Personal Assistant Tasks`.
   * Thực hiện thêm dòng mới và map các trường dữ liệu:
     - `Ngày tạo`: `{{ $today.format('yyyy-MM-dd HH:mm:ss') }}`
     - `Tên việc`: `{{ $json.task_name }}`
     - `Deadline`: `{{ $json.deadline }}`
     - `Độ ưu tiên`: `{{ $json.priority }}`
     - `Ghi chú`: `{{ $json.note }}`
     - `Kênh thông báo`: `{{ $json.notification_channel }}`
     - `Trạng thái`: `Chưa hoàn thành`

3. **Switch Node (Định tuyến):**
   * Kiểm tra điều kiện trường `notification_channel`.
   * Chia làm 3 nhánh đầu ra:
     - Nhánh 1: Giá trị bằng `instagram` -> Chuyển đến node **Instagram HTTP Request**.
     - Nhánh 2: Giá trị bằng `facebook` -> Chuyển đến node **Facebook Messenger**.
     - Nhánh 3: Giá trị bằng `telegram` -> Chuyển đến node **Telegram Bot**.

4. **Instagram DM (HTTP Request Node):**
   * **Method:** `POST`
   * **URL:** `https://graph.facebook.com/v19.0/me/messages`
   * **Headers:** `Authorization: Bearer <LITELLM_API_KEY_OR_META_TOKEN>`
   * **Body (JSON):**
     ```json
     {
       "recipient": { "id": "<YOUR_INSTAGRAM_USER_ID>" },
       "message": { "text": "🔔 Ghi nhận công việc mới vào Google Sheets:\n\n📌 Tên việc: {{ $('Webhook').item.json.task_name }}\n⏰ Deadline: {{ $('Webhook').item.json.deadline }}\n🔥 Độ ưu tiên: {{ $('Webhook').item.json.priority }}" }
     }
     ```

5. **Facebook Messenger (HTTP Request Node):**
   * Tương tự Instagram, chỉ thay đổi recipient ID thành **Facebook User PSID**.

6. **Telegram Node (Send Message):**
   * Sử dụng node Telegram tích hợp sẵn của n8n, gửi tin nhắn định dạng Markdown thông báo.

---

## 3. Cách Import nhanh qua File Template

Chúng tôi đã xuất sẵn cấu hình toàn bộ luồng trên tại file [n8n-workflow-template.json](file:///d:/Projects/personal-workflow-bot/ai-service/docs/components/n8n-workflow-template.json).

### Các bước Import:
1. Mở file [n8n-workflow-template.json](file:///d:/Projects/personal-workflow-bot/ai-service/docs/components/n8n-workflow-template.json) và copy toàn bộ nội dung JSON.
2. Trên màn hình làm việc của n8n, tạo một Workflow trống.
3. Sử dụng phím tắt `Ctrl + V` (hoặc click chuột phải chọn **Import from JSON**).
4. Cấu hình lại các API Key/Token và chọn file Google Sheets của bạn ở các Node tương ứng.
5. Bật nút **Active** ở góc trên cùng bên phải để kích hoạt Workflow chạy 24/7.
