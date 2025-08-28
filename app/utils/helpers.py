# ========== app/utils/helpers.py ==========
from datetime import datetime, timedelta
from flask import current_app
import os
import secrets
from PIL import Image

def save_picture(form_picture, folder):
    """Save uploaded picture with random filename"""
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(form_picture.filename)
    picture_fn = random_hex + f_ext
    picture_path = os.path.join(current_app.root_path, 'static', folder, picture_fn)
    
    # Resize image
    output_size = (150, 150)
    img = Image.open(form_picture)
    img.thumbnail(output_size)
    img.save(picture_path)
    
    return picture_fn

def time_ago(timestamp):
    """Convert timestamp to 'time ago' format"""
    now = datetime.utcnow()
    diff = now - timestamp
    
    if diff.days > 0:
        if diff.days == 1:
            return 'Hôm qua'
        elif diff.days < 7:
            return f'{diff.days} ngày trước'
        else:
            return timestamp.strftime('%d/%m/%Y')
    
    hours = diff.seconds // 3600
    if hours > 0:
        return f'{hours} giờ trước'
    
    minutes = diff.seconds // 60
    if minutes > 0:
        return f'{minutes} phút trước'
    
    return 'Vừa xong'

def format_message_time(timestamp):
    """Format message timestamp"""
    now = datetime.utcnow()
    if timestamp.date() == now.date():
        return timestamp.strftime('%H:%M')
    elif timestamp.date() == (now - timedelta(days=1)).date():
        return f'Hôm qua {timestamp.strftime("%H:%M")}'
    else:
        return timestamp.strftime('%d/%m %H:%M')
