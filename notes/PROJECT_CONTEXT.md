# AIチャット用の概要：リマインダー機能付きメモアプリ(公開版)

## 前提
- Flask学習用の個人開発アプリ。就職活動でのソース公開用に、E2EE導入前の版を別プロジェクトにしたもの
- フォルダ名: Web_development_with_flask_v2
- E2EE版は別プロジェクトで開発中。DB、DBユーザー、SECRET_KEY、Cookie名は分ける方針
- 環境: Windows、PyCharm、Python 3.13、MySQL(ホストPC上)

## 構成
- Flask 3.1 + Blueprint(routes/ の auth, memo, trash, reminder)
- DB: 素のSQLAlchemy 2.0スタイル(scoped_session、Flask-SQLAlchemyは使わない)、PyMySQL、Alembic
- フォーム: 素のWTForms。CSRF対策はFlask-WTFのCSRFProtect
- 認証: Flask-Login。レート制限: Flask-Limiter(extensions.py、ログインのPOSTのみ)
- 画面: Jinja2 + Bootstrap-Flask
- 実行: ローカルは python app.py、Dockerは NGINX → Gunicorn(2ワーカー、wsgi:application)。DBは host.docker.internal

## データモデル(models.py)
- user: unum(PK), userid(一意), password(ハッシュ)
- memo: id, title, body, writer(FK user.unum), is_deleted
- reminder: id, memo_id(FK memo.id), remind_at, is_enabled, notified_at
- 1メモにつきリマインダーは最大1件(reminders[0]を使う)

## ルート
- /signup, /login, /logout, /index/delete-account
- / (一覧), /regist, /<id>/edit, /<id>/delete(論理削除)
- /trash, /trash/restore, /trash/purge, /trash/purge-all
- POST /api/check_reminders: 期限が来た未通知リマインダーを返し、通知済みにする(ブラウザ側がポーリング)

## 仕様と注意点
- タイトルと本文は、どちらか一方があればよい
- ユーザーIDは半角英数字と !@#$%^&*、パスワードは同じ文字種で4〜16文字
- SESSION_COOKIE_SECURE=True
- 環境変数: SECRET_KEY, DB_USER, DB_PASSWORD, DB_PORT, DB_NAME, DB_HOST, RUNNING_IN_DOCKER, SQL_ECHO, RATELIMIT_STORAGE_URI

## 確認・対応が必要な点(2026-12-15時点、直したら削除する)
- 新規登録(regist)は通知の有効/無効チェックを反映していない
- delete_account のGETは index.html に memo_list を渡していない
- NGINX経由のレート制限には ProxyFix が必要(適用状況を確認)
- requirements.txt に cryptography がない
