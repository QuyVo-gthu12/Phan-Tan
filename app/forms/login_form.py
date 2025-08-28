# ========== app/forms/login_form.py ==========
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Email

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()],
                       render_kw={'placeholder': 'Nhập email của bạn'})
    password = PasswordField('Mật khẩu', validators=[DataRequired()],
                            render_kw={'placeholder': 'Nhập mật khẩu'})
    remember_me = BooleanField('Ghi nhớ đăng nhập')
    submit = SubmitField('Đăng nhập')