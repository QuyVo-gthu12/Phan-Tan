from flask import Flask, redirect, url_for
from app.extensions import db, bcrypt, login_manager, socketio, migrate
from app.config import Config
from flask_admin import Admin
from flask_admin.contrib.sqla import ModelView
from flask_admin.base import AdminIndexView
from flask_login import current_user
from app.models import User
import redis
import time

# Khởi tạo Redis (global scope) với kiểm tra kết nối
try:
    r = redis.Redis(host='localhost', port=6379, db=0)
    r.ping()  # Kiểm tra kết nối
except redis.ConnectionError as e:
    print(f"Redis không kết nối được: {e}. Vui lòng kiểm tra server Redis.")
    exit(1)

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize extensions
    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    socketio.init_app(
        app, 
        cors_allowed_origins="*", 
        async_mode=app.config.get('SOCKETIO_ASYNC_MODE', 'threading')
    )
    
    # Configure login manager
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Vui lòng đăng nhập để truy cập trang này.'
    login_manager.login_message_category = 'info'
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Tùy chỉnh Admin Index View
    class CustomAdminIndexView(AdminIndexView):
        def is_accessible(self):
            return current_user.is_authenticated and current_user.is_admin
        
        def inaccessible_callback(self, name, **kwargs):
            return redirect(url_for('auth.login'))

    # Khởi tạo Flask-Admin với template tùy chỉnh
    admin = Admin(app, name='UTY Messenger Admin', template_mode='bootstrap3', index_view=CustomAdminIndexView(template='admin/index.html'))
    
    # Tùy chỉnh giao diện admin cho User
    class UserAdmin(ModelView):
        column_list = ('id', 'username', 'email', 'is_online', 'last_seen', 'is_admin')
        form_columns = ('username', 'email', 'password_hash', 'is_admin')
        column_searchable_list = ('username', 'email')
        column_filters = ('is_online', 'is_admin')
        can_delete = True
        can_edit = True
        can_create = True
        
        def is_accessible(self):
            return current_user.is_authenticated and getattr(current_user, 'is_admin', False)
        
        def inaccessible_callback(self, name, **kwargs):
            return 'Bạn không có quyền truy cập trang quản trị. Vui lòng liên hệ admin.'

    # Đăng ký UserAdmin với tên endpoint rõ ràng
    admin.add_view(UserAdmin(User, db.session, name='Users', endpoint='user'))

    # Register blueprints
    from app.routes.auth_routes import auth_bp
    from app.routes.chat_routes import chat_bp
    from app.routes.api_routes import api_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(api_bp, url_prefix='/api')
    
    # Register socket events
    from app.sockets import register_socket_events
    register_socket_events(socketio)
    
    # Thêm background task để subscribe Redis
    def subscribe_user_status():
        while True:
            try:
                pubsub = r.pubsub()
                pubsub.subscribe('user_status', 'notifications')
                print("Subscribed to user_status and notifications channels")
                for message in pubsub.listen():
                    if message['type'] == 'message':
                        channel = message['channel'].decode()
                        data = message['data'].decode()
                        if channel == 'user_status':
                            user_id, status = data.split(':')
                            print(f"Emitting user_status: {user_id} - {status}")
                            socketio.emit('user_status', {
                                'user_id': int(user_id),
                                'status': status
                            }, namespace='/chat')
                        elif channel == 'notifications':
                            user_id, event, conversation_id = data.split(':')
                            if event == 'new_message':
                                socketio.emit('new_message_notification', {
                                    'conversation_id': int(conversation_id)
                                }, to=str(user_id), namespace='/chat')
                    elif message['type'] == 'unsubscribe':
                        print("Unsubscribed from user_status channel")
                        break
            except redis.ConnectionError as e:
                print(f"Mất kết nối Redis: {e}. Đang thử lại sau 5 giây...")
                time.sleep(5)

    from threading import Thread
    Thread(target=subscribe_user_status, daemon=True).start()
    
    # NOTE:
    # Dùng Flask-Migrate cho quản lý schema:
    # flask db migrate
    # flask db upgrade
    # => Không dùng db.create_all() ở đây để tránh sai lệch schema
    
    return app