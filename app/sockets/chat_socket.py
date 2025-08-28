# app/sockets/chat_socket.py
import redis
from flask_socketio import emit, join_room, leave_room, Namespace
from flask_login import current_user
from flask import request
from app.extensions import db, socketio
from datetime import datetime
from sqlalchemy import or_, and_
from app.models import User, Conversation, Message

# Khởi tạo Redis
r = redis.Redis(host='localhost', port=6379, db=0)

# Store active users in-memory (for single-process development)
active_users = {}

class ChatNamespace(Namespace):
    def on_connect(self):
        """Xử lý khi client kết nối."""
        if current_user.is_authenticated:
            user = User.query.get(current_user.id)
            if user:
                user.is_online = True
                user.last_seen = datetime.utcnow()
                db.session.commit()
                
                active_users[request.sid] = current_user.id
                
                # Publish trạng thái online đến Redis
                r.publish('user_status', f"{current_user.id}:online")
                emit('user_status', {
                    'user_id': current_user.id,
                    'status': 'online'
                }, namespace='/chat')  # Gửi đến namespace thay vì broadcast
                print(f'[CONNECT] User {current_user.username} connected (sid={request.sid})')

    def on_disconnect(self):
        """Xử lý khi client ngắt kết nối."""
        sid = request.sid
        if sid in active_users and current_user.is_authenticated:
            user_id = active_users[sid]
            user = User.query.get(user_id)
            if user:
                user.is_online = False
                user.last_seen = datetime.utcnow()
                db.session.commit()
                
                r.publish('user_status', f"{user_id}:offline")
                emit('user_status', {
                    'user_id': user_id,
                    'status': 'offline'
                }, namespace='/chat')
            
            del active_users[sid]
            print(f'[DISCONNECT] User {user_id} disconnected (sid={sid})')

    def on_join_room(self, data):
        """Xử lý khi client tham gia một room."""
        room = data.get('room')
        if not room or not current_user.is_authenticated:
            print(f'[JOIN_ERROR] Failed to join room: {room}, user not authenticated or room invalid')
            return
        join_room(room)
        print(f'[JOIN] Joined room: {room} for user {current_user.username}')
        emit('status', {
            'msg': f'{current_user.username} has entered the room.'
        }, room=room)

    def on_leave_room(self, data):
        """Xử lý khi client rời khỏi room."""
        room = data.get('room')
        if not room or not current_user.is_authenticated:
            return
        leave_room(room)
        emit('status', {
            'msg': f'{current_user.username} has left the room.'
        }, room=room)

    def on_send_message(self, data):
        """Xử lý khi gửi tin nhắn."""
        if not current_user.is_authenticated:
            print('[SEND_ERROR] User not authenticated, message not sent')
            return
        
        content = data.get('content', '').strip()
        recipient_id = data.get('recipient_id')
        if not content or not recipient_id:
            print('[SEND_ERROR] Invalid content or recipient_id')
            return

        conversation = Conversation.query.filter(
            or_(
                and_(Conversation.participant1_id == current_user.id, Conversation.participant2_id == recipient_id),
                and_(Conversation.participant1_id == recipient_id, Conversation.participant2_id == current_user.id)
            )
        ).first()

        if not conversation:
            conversation = Conversation(participant1_id=current_user.id, participant2_id=recipient_id)
            db.session.add(conversation)
            db.session.flush()

        message = Message(content=content, sender_id=current_user.id, recipient_id=recipient_id, conversation_id=conversation.id)
        db.session.add(message)
        conversation.updated_at = datetime.utcnow()
        db.session.commit()

        message_data = {
            'id': message.id,
            'content': content,
            'sender_id': current_user.id,
            'sender_username': current_user.username,
            'recipient_id': recipient_id,
            'conversation_id': conversation.id,
            'timestamp': message.created_at.strftime('%H:%M')
        }

        target_room = f"conversation_{conversation.id}"
        
        # Kiểm tra xem người nhận có online không
        recipient = User.query.get(recipient_id)
        if recipient and recipient.is_online:
            # Gửi yêu cầu tham gia phòng cho người nhận
            emit('join_room_if_needed', {'room': target_room, 'conversation_id': conversation.id}, to=str(recipient_id), namespace='/chat')
        else:
            # Gửi thông báo cho người nhận khi họ online (lưu vào Redis để xử lý sau)
            r.publish('notifications', f"{recipient_id}:new_message:{conversation.id}")

        # Gửi tin nhắn đến phòng
        emit('receive_message', message_data, room=target_room)
        r.publish(target_room, str(message_data))
        print(f'[SEND] Emitted message to room: {target_room} with data: {message_data}')

    def on_delete_message(self, data):
        """Xử lý khi xóa tin nhắn."""
        if not current_user.is_authenticated:
            return
        
        message_id = data.get('message_id')
        if not message_id:
            return

        message = Message.query.get(message_id)
        if not message or message.sender_id != current_user.id:
            return emit('error', {'message': 'Bạn không có quyền xóa tin nhắn này'}, room=request.sid)

        message.is_deleted = True
        db.session.commit()

        r.publish(f"conversation_{message.conversation_id}", f"delete:{message_id}")
        emit('message_deleted', {'message_id': message_id}, room=f"conversation_{message.conversation_id}")

    def on_typing(self, data):
        """Xử lý trạng thái gõ tin nhắn."""
        if not current_user.is_authenticated:
            return
        
        conv_id = data.get('conversation_id')
        if not conv_id:
            return
        room = f"conversation_{conv_id}"
        r.publish(room, f"typing:{current_user.id}:{current_user.username}")
        emit('user_typing', {
            'user_id': current_user.id,
            'username': current_user.username
        }, room=room, include_self=False)

    def on_stop_typing(self, data):
        """Xử lý khi dừng gõ tin nhắn."""
        if not current_user.is_authenticated:
            return
        
        conv_id = data.get('conversation_id')
        if not conv_id:
            return
        room = f"conversation_{conv_id}"
        r.publish(room, f"stop_typing:{current_user.id}")
        emit('user_stop_typing', {
            'user_id': current_user.id
        }, room=room, include_self=False)

    def on_mark_as_read(self, data):
        """Xử lý khi đánh dấu tin nhắn đã đọc."""
        if not current_user.is_authenticated:
            return
        
        conversation_id = data.get('conversation_id')
        if not conversation_id:
            return
        
        Message.query.filter(
            Message.conversation_id == conversation_id,
            Message.recipient_id == current_user.id,
            Message.is_read == False,
            Message.is_deleted == False
        ).update({'is_read': True})
        db.session.commit()
        
        r.publish(f"conversation_{conversation_id}", f"read:{current_user.id}")
        emit('messages_read', {
            'conversation_id': conversation_id,
            'reader_id': current_user.id
        }, room=f"conversation_{conversation_id}")

# Đăng ký namespace
socketio.on_namespace(ChatNamespace('/chat'))

def register_socket_events(socketio_instance):
    pass  # Namespace đã xử lý, không cần thêm gì