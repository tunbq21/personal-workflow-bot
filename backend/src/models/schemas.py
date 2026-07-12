from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    message: str = Field(..., max_length=1000, description="Nội dung chat, tối đa 1000 ký tự")
    thread_id: str = Field(..., max_length=50, description="ID của phiên chat, tối đa 50 ký tự")

class PinMessageRequest(BaseModel):
    message_content: str = Field(..., description="Nội dung tin nhắn cần ghim")
    thread_id: str = Field(..., description="ID của phiên chat")
    role: str = Field(..., description="role của người gửi (user hoặc agent)")

class UserSettings(BaseModel):
    default_channels: list[str] = Field(default=["facebook"], description="Danh sách các nền tảng nhận thông báo mặc định")
