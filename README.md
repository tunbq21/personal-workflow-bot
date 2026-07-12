# Personal Workflow Bot (Personal Assistant)

Dự án Personal Workflow Bot là một hệ thống trợ lý cá nhân đa năng, được thiết kế để tự động hóa các quy trình làm việc (workflow), cung cấp giao diện người dùng tương tác, và tích hợp các dịch vụ AI để hỗ trợ các tác vụ thông minh. Hệ thống sử dụng kiến trúc microservices và được quản lý dễ dàng thông qua Docker Compose.

## 🚀 Kiến trúc & Công nghệ

Dự án được xây dựng với các thành phần và công nghệ chính sau:

- **Backend**: Xây dựng bằng **Python** và **FastAPI**, cung cấp API hiệu năng cao và phục vụ giao diện frontend. Backend đóng vai trò là trung tâm xử lý logic và điều phối các dịch vụ.
- **Frontend**: Giao diện web tĩnh (HTML/CSS/JS) được phục vụ trực tiếp qua FastAPI. Cung cấp giao diện tương tác cho người dùng.
- **Cơ sở dữ liệu**: Sử dụng **MongoDB** để lưu trữ dữ liệu phi cấu trúc và thông tin người dùng/workflow.
- **Message Broker & Cache**: Tích hợp **RabbitMQ** và **Redis** để hỗ trợ xử lý các tác vụ bất đồng bộ và làm bộ nhớ đệm (cache) giúp tăng tốc độ hệ thống.
- **Workflow Automation**: Tích hợp **n8n** - một công cụ tự động hóa quy trình mạnh mẽ, cho phép tạo các luồng công việc tự động tùy biến linh hoạt.
- **AI Service**: Dịch vụ AI chuyên biệt, xử lý các tác vụ như phân tích ngôn ngữ tự nhiên, học máy, hay tích hợp với các mô hình ngôn ngữ lớn (LLM).
- **Môi trường & Triển khai**: Sử dụng **Docker** và **Docker Compose** để thiết lập, đồng bộ và chạy tất cả các dịch vụ (container) một cách dễ dàng.

## 📂 Cấu trúc thư mục

```text
personal-workflow-bot/
├── ai-service/          # Mã nguồn cho dịch vụ AI (AI model/integration)
├── backend/             # Máy chủ FastAPI (API routes, database connection, cấu hình)
│   ├── src/             # Core logic, rate limiting, v.v.
│   └── Dockerfile       # Dockerfile riêng cho backend
├── frontend/            # Giao diện web tĩnh phục vụ qua FastAPI (index.html, static files)
├── n8n-workflow/        # Dữ liệu/cấu hình liên quan đến n8n workflows
├── docker-compose.yml   # File cấu hình để chạy toàn bộ hệ thống qua Docker
└── README.md            # Tài liệu dự án
```

## ⚙️ Hướng dẫn cài đặt & Chạy dự án

### Yêu cầu tiên quyết
- Đã cài đặt **Docker** và **Docker Compose** trên máy tính.

### Các bước khởi chạy

1. **Clone dự án (nếu chưa có):**
   Mở terminal và di chuyển vào thư mục dự án.
   ```bash
   cd d:\Projects\personal-workflow-bot
   ```

2. **Chạy các dịch vụ bằng Docker Compose:**
   Sử dụng lệnh sau để tải các image cần thiết (nếu chưa có) và khởi động tất cả các container dưới dạng background (chạy ngầm).
   ```bash
   docker-compose up -d --build
   ```
   *Lệnh này sẽ khởi chạy các dịch vụ: `mongodb`, `rabbitmq`, `redis`, `backend`, và `n8n`.*

3. **Kiểm tra trạng thái:**
   Để xem các container đang chạy:
   ```bash
   docker-compose ps
   ```

4. **Truy cập các dịch vụ:**
   - **Frontend / Backend API**: Truy cập trình duyệt tại địa chỉ [http://localhost:8000](http://localhost:8000). Giao diện tĩnh sẽ hiển thị ở trang chủ, và bạn có thể kiểm tra Swagger UI (Tài liệu API) tại [http://localhost:8000/docs](http://localhost:8000/docs).
   - **n8n Workflow Dashboard**: Truy cập n8n UI tại [http://localhost:5678](http://localhost:5678).
   - **RabbitMQ Dashboard**: Truy cập tại [http://localhost:15672](http://localhost:15672) (User/Pass mặc định: `guest` / `guest`).

### Dừng hệ thống
Để dừng và tắt toàn bộ các container, bạn chạy lệnh:
```bash
docker-compose down
```

## 🛠 Phát triển (Development)

Trong quá trình phát triển, nếu bạn thay đổi mã nguồn trong thư mục `backend` và muốn chạy trực tiếp không qua Docker, bạn có thể thực hiện:
```bash
cd backend
pip install -r requirements.txt # (hoặc tạo môi trường ảo)
uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```
*Lưu ý: Bạn vẫn cần đảm bảo các dịch vụ như MongoDB, Redis, và RabbitMQ đang hoạt động, có thể chạy riêng lẻ hoặc bật qua Docker Compose.*
