import os

from flask import Flask, redirect, url_for, request
from flask_bootstrap import Bootstrap5
from flask_login import LoginManager, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.middleware.proxy_fix import ProxyFix

from .database import Session
from .extensions import limiter
from .models import User
from .routes.auth import auth_bp
from .routes.memo import memo_bp
from .routes.reminder import reminder_bp
from .routes.trash import trash_bp


def create_app():
    app = Flask(__name__)

    # NGINXが付けるX-Forwarded-Forから、接続元のIPを取得する
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)

    # 固定されたSECRET_KEYを環境変数から取得し、なければ起動時にエラーにする
    secret_key = os.environ.get("SECRET_KEY")
    if not secret_key:
        raise RuntimeError("SECRET_KEYが設定されていません")

    app.config.update(
        SECRET_KEY=secret_key,
        SESSION_COOKIE_NAME="public_flask_memo_nginx_session",
        SESSION_COOKIE_SECURE=True,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        # BootstrapのCSS・JavaScriptをローカルから読み込む
        BOOTSTRAP_SERVE_LOCAL=True,
    )

    # 拡張機能の登録
    limiter.init_app(app)
    CSRFProtect(app)
    Bootstrap5(app)

    login_manager = LoginManager()
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return Session.get(User, int(user_id))

    @login_manager.unauthorized_handler
    def unauthorized():
        return redirect(url_for("auth.login"))

    @app.after_request
    def prevent_cache(response):
        # ログイン中のレスポンスをキャッシュさせない
        if current_user.is_authenticated and request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        return response

    @app.teardown_appcontext
    def remove_session(exception=None):
        Session.remove()

    # Blueprintの登録
    app.register_blueprint(auth_bp)
    app.register_blueprint(memo_bp)
    app.register_blueprint(trash_bp)
    app.register_blueprint(reminder_bp)

    return app