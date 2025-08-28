# ========== app/routes/chat_routes.py ==========

from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required, current_user
from app.models import User, Conversation, Message
from app.extensions import db
from sqlalchemy import or_, and_

chat_bp = Blueprint('chat', __name__)

# ========== Trang chính ==========
@chat_bp.route('/')
@login_required
def index():
    conversations = Conversation.query.filter(
        or_(
            Conversation.participant1_id == current_user.id,
            Conversation.participant2_id == current_user.id
        )
    ).order_by(Conversation.updated_at.desc()).all()

    all_users = User.query.filter(User.id != current_user.id).all()

    return render_template('chat/index.html',
                           conversations=conversations,
                           all_users=all_users)

# ========== API: Lấy hoặc tạo conversation ==========
@chat_bp.route('/conversation/<int:user_id>', methods=['GET'])
@login_required
def get_or_create_conversation(user_id):
    """Trả về dữ liệu conversation với user_id (tạo mới nếu chưa có)"""
    other_user = User.query.get_or_404(user_id)

    conversation = Conversation.query.filter(
        or_(
            and_(Conversation.participant1_id == current_user.id,
                 Conversation.participant2_id == user_id),
            and_(Conversation.participant1_id == user_id,
                 Conversation.participant2_id == current_user.id)
        )
    ).first()

    # Nếu chưa có thì tạo mới
    if not conversation:
        conversation = Conversation(
            participant1_id=current_user.id,
            participant2_id=user_id
        )
        db.session.add(conversation)
        db.session.commit()

    messages = conversation.messages.filter_by(is_deleted=False).order_by(Message.created_at.asc()).all()

    return jsonify({
        "conversation_id": conversation.id,
        "other_user": other_user.to_dict(),
        "messages": [msg.to_dict() for msg in messages if msg]
    })

# ========== API: Gửi tin nhắn ==========
@chat_bp.route('/conversation/<int:conversation_id>/send', methods=['POST'])
@login_required
def send_message(conversation_id):
    """REST API gửi tin nhắn (nếu bạn không dùng socketio emit trực tiếp)"""
    data = request.json
    content = data.get("content", "").strip()

    if not content:
        return jsonify({"error": "Nội dung không được để trống"}), 400

    conversation = Conversation.query.get_or_404(conversation_id)

    # Xác định người nhận
    if conversation.participant1_id == current_user.id:
        recipient_id = conversation.participant2_id
    elif conversation.participant2_id == current_user.id:
        recipient_id = conversation.participant1_id
    else:
        return jsonify({"error": "Bạn không thuộc conversation này"}), 403

    msg = Message(
        content=content,
        sender_id=current_user.id,
        recipient_id=recipient_id,
        conversation_id=conversation.id
    )

    db.session.add(msg)
    conversation.updated_at = db.func.now()
    db.session.commit()

    return jsonify(msg.to_dict())

# ========== API: Xóa tin nhắn ==========
@chat_bp.route('/message/<int:message_id>/delete', methods=['POST'])
@login_required
def delete_message(message_id):
    message = Message.query.get_or_404(message_id)
    if message.sender_id != current_user.id:
        return jsonify({"error": "Bạn không có quyền xóa tin nhắn này"}), 403

    message.is_deleted = True
    db.session.commit()

    return jsonify({"success": "Tin nhắn đã được xóa"})