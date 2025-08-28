from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError

class RegisterForm(FlaskForm):
    username = StringField(
        'Tên người dùng',
        validators=[DataRequired(), Length(min=4, max=20)],
        render_kw={'placeholder': 'Nhập tên người dùng'}
    )
    email = StringField(
        'Email',
        validators=[DataRequired(), Email()],
        render_kw={'placeholder': 'Nhập email của bạn'}
    )
    password = PasswordField(
        'Mật khẩu',
        validators=[DataRequired(), Length(min=6)],
        render_kw={'placeholder': 'Nhập mật khẩu'}
    )
    confirm_password = PasswordField(   # 👈 Đổi tên để match với template
        'Xác nhận mật khẩu',
        validators=[DataRequired(), EqualTo('password', message="Mật khẩu không khớp")],
        render_kw={'placeholder': 'Nhập lại mật khẩu'}
    )
    submit = SubmitField('Đăng ký')

    def validate_username(self, username):
        from app.models import User   # Import ở đây để tránh vòng lặp
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Tên người dùng đã tồn tại. Vui lòng chọn tên khác.')

    def validate_email(self, email):
        from app.models import User   # Import ở đây để tránh vòng lặp
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email đã được sử dụng. Vui lòng chọn email khác.')
