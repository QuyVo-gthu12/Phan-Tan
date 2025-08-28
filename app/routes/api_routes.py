from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app.extensions import db
from sqlalchemy import or_

api_bp = Blueprint('api', __name__)

@api_bp.route('/users')
@login_required
def get_users():
    from app.models import User   # ✅ import cục bộ
    
    users = User.query.filter(User.id != current_user.id).all()
    return jsonify([user.to_dict() for user in users])

@api_bp.route('/conversations')
@login_required
def get_conversations():
    from app.models import Conversation   # ✅ import cục bộ
    
    conversations = Conversation.query.filter(
        or_(
            Conversation.participant1_id == current_user.id,
            Conversation.participant2_id == current_user.id
        )
    ).order_by(Conversation.updated_at.desc()).all()
    
    result = []
    for conv in conversations:
        other_user = conv.get_other_participant(current_user.id)
        last_message = conv.get_last_message()
        
        result.append({
            'id': conv.id,
            'other_user': other_user.to_dict() if other_user else None,
            'last_message': last_message.to_dict() if last_message else None,
            'updated_at': conv.updated_at.isoformat()
        })
    
    return jsonify(result)
