from flask import Blueprint, redirect, request, render_template, abort, url_for
from flask_login import login_required, logout_user, login_user, current_user
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash

from reminder_app.config import API_REGISTER_LIMIT
from reminder_app.database import Session
from reminder_app.extensions import limiter
from reminder_app.models import User
from reminder_app.forms import SignupForm, LoginForm

# Blueprintオブジェクトの作成
auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/logout", methods=['POST'])
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))


@auth_bp.route("/signup", methods=['GET', 'POST'])
@limiter.limit(API_REGISTER_LIMIT, methods=["POST"])
def signup():
    error_message = ''
    form = SignupForm(request.form)
    if request.method == 'POST' and form.validate():
        userid = form.userid.data
        password = form.password.data

        user_check = Session.scalar(select(User).where(User.userid == userid))

        if not user_check:
            pass_hash = generate_password_hash(password)
            new_user = User(userid=userid, password=pass_hash)
            try:
                Session.add(new_user)
                Session.commit()
            except IntegrityError:
                Session.rollback()
                error_message = 'ログインに失敗しました'
            else:
                return redirect(url_for('auth.login'))
        else:
            error_message = '違うIDを使ってください'

    return render_template('signup.html', form=form, error_message=error_message)


@auth_bp.route("/login", methods=['GET', 'POST'])
@limiter.limit(API_REGISTER_LIMIT, methods=["POST"])
def login():
    error_message = ''
    userid = ''
    form = LoginForm(request.form)

    if request.method == 'POST' and form.validate():
        userid = form.userid.data
        password = form.password.data
        # ログインのチェック
        user_data = Session.scalar(select(User).where(User.userid == userid))
        if user_data is not None:
            if check_password_hash(user_data.password, password):
                login_user(user_data)
                return redirect(url_for('memo.top'))

        error_message = 'Login failed'

    return render_template('login.html', userid=userid, form=form, error_message=error_message)


@auth_bp.route("/index/delete-account", methods=['POST'])
@login_required
def delete_account():
    account = Session.scalar(
        select(User).where(User.unum == current_user.unum))

    if account is None:
        abort(404)

    if request.method == 'POST':
        # 画面からの登録情報の取得
        Session.delete(account)
        Session.commit()
        logout_user()
        return redirect(url_for('auth.login'))

    return render_template('index.html')
