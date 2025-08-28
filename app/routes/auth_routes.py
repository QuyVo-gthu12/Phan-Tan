from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.forms.login_form import LoginForm
from app.forms.register_form import RegisterForm
from app.extensions import db

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('chat.index'))
    
    from app.models import User
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember_me.data)

            # Cập nhật trạng thái online
            user.is_online = True
            db.session.commit()

            # Điều hướng dựa trên quyền admin
            if user.is_admin:
                flash('Đăng nhập thành công với quyền admin!', 'success')
                return redirect(url_for('admin.index'))  # Chuyển đến dashboard admin
            else:
                flash('Đăng nhập thành công!', 'success')
                return redirect(url_for('chat.index'))

        else:
            flash('Email hoặc mật khẩu không chính xác. Vui lòng thử lại.', 'danger')
    
    return render_template('auth/login.html', title='Đăng nhập', form=form)


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('chat.index'))
    
    from app.models import User
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash('Tên đăng nhập đã tồn tại. Vui lòng chọn tên khác.', 'danger')
            return redirect(url_for('auth.register'))
        if User.query.filter_by(email=form.email.data).first():
            flash('Email đã được sử dụng. Vui lòng chọn email khác.', 'danger')
            return redirect(url_for('auth.register'))

        user = User(
            username=form.username.data,
            email=form.email.data
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        
        flash('Đăng ký thành công! Bạn có thể đăng nhập ngay bây giờ.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html', title='Đăng ký', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    if current_user.is_authenticated:
        current_user.is_online = False
        db.session.commit()
    
    logout_user()
    flash('Bạn đã đăng xuất thành công!', 'info')
    return redirect(url_for('auth.login'))