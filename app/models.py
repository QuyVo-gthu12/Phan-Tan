# ========== app/models.py ==========
from datetime import datetime
from app.extensions import db, bcrypt
from flask_login import UserMixin
from sqlalchemy import or_
import uuid  # Thêm để hỗ trợ UUID nếu cần

# ==============================
# User Model
# ==============================
class User(UserMixin, db.Model):
    __tablename__ = "user"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    avatar = db.Column(db.String(100), default="default.png")
    is_online = db.Column(db.Boolean, default=False)
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_admin = db.Column(db.Boolean, default=False)  # Thêm cột để kiểm tra quyền admin

    # Relationships
    sent_messages = db.relationship(
        "Message",
        foreign_keys="Message.sender_id",
        backref="sender",
        lazy="dynamic"
    )
    received_messages = db.relationship(
        "Message",
        foreign_keys="Message.recipient_id",
        backref="recipient",
        lazy="dynamic"
    )
    conversations = db.relationship(
        "Conversation",
        primaryjoin="or_(User.id == Conversation.participant1_id, User.id == Conversation.participant2_id)",
        lazy="dynamic",
        viewonly=True
    )

    # Methods
    def set_password(self, password: str):
        """Mã hóa mật khẩu"""
        self.password_hash = bcrypt.generate_password_hash(password).decode("utf-8")

    def check_password(self, password: str) -> bool:
        """Kiểm tra mật khẩu"""
        return bcrypt.check_password_hash(self.password_hash, password)

    def get_avatar_letter(self):
        """Lấy chữ cái đầu làm avatar text"""
        return self.username[0].upper() if self.username and len(self.username) > 0 else "U"

    def to_dict(self):
        """Trả về dữ liệu JSON"""
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "avatar": self.avatar,
            "is_online": self.is_online,
            "last_seen": self.last_seen.isoformat() if self.last_seen else None,
            "is_admin": self.is_admin,  # Thêm để hiển thị quyền admin trong admin panel
        }


# ==============================
# Conversation Model
# ==============================
class Conversation(db.Model):
    __tablename__ = "conversation"

    id = db.Column(db.Integer, primary_key=True)
    participant1_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    participant2_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    participant1 = db.relationship("User", foreign_keys=[participant1_id], backref="conversations1")
    participant2 = db.relationship("User", foreign_keys=[participant2_id], backref="conversations2")
    messages = db.relationship(
        "Message",
        backref="conversation",
        lazy="dynamic",
        order_by="Message.created_at",
        cascade="all, delete-orphan"
    )

    # Methods
    def get_other_participant(self, current_user_id):
        """Trả về user còn lại trong cuộc trò chuyện"""
        if self.participant1_id == current_user_id:
            return self.participant2
        elif self.participant2_id == current_user_id:
            return self.participant1
        return None

    def get_last_message(self):
        """Lấy tin nhắn cuối cùng (chưa xóa)"""
        return self.messages.filter_by(is_deleted=False).order_by(Message.created_at.desc()).first()


# ==============================
# Message Model
# ==============================
class Message(db.Model):
    __tablename__ = "message"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))  # Thay bằng UUID
    content = db.Column(db.Text, nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    recipient_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey("conversation.id"), nullable=False, index=True)
    is_read = db.Column(db.Boolean, default=False)
    is_deleted = db.Column(db.Boolean, default=False)  # Đánh dấu xóa
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        """Trả về dữ liệu JSON, ẩn nếu đã xóa"""
        if self.is_deleted:
            return None
        return {
            "id": self.id,
            "content": self.content,
            "sender_id": self.sender_id,
            "recipient_id": self.recipient_id,
            "conversation_id": self.conversation_id,
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat(),
            "sender_username": self.sender.username if self.sender else None,
        }