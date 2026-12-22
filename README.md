# リマインダー機能付きメモアプリ

## 概要
メモ帳のWebアプリです。通知日時を設定することでリマインダーとしても機能します。<br>Webアプリ開発の基礎を習得する目的で、PythonのWebフレームワークFlaskを使用して製作しました。<br>開発プロセスにおいては、生成AI（ChatGPT、Claude）をコーディング・アシスタントとして活用しました。<br>要件定義、プロンプトの設計、出力コードの読解、環境構築および動作検証・デバッグを行いながら完成させました。

<!-- スクリーンショット(一覧画面・編集画面・通知)を追加 -->

## 背景と目的
- 2026年6月からPythonの学習を始め、9月からFlaskというWeb開発フレームワークについての学習を開始しました。
- ルーティング、リクエスト処理、データベース操作など、Webアプリの基本構成について一通り学ぶことを第一の目的としました。
- DockerやNGINXを使った実行環境の構築を手掛けることを第二の目的としました。
- Web開発の学習をしつつも、実際に使える便利なものを作ることを第三の目的としました。

## ディレクトリ構成
```text
.
├── alembic                 # DBマイグレーション
│   ├── versions
│   │   └── 877b5ed3146d_initial_schema.py
│   ├── env.py
│   └── script.py.mako
├── nginx
│   └── default.conf        # リバースプロキシ設定
├── reminder_app
│   ├── routes              # 画面・APIごとの処理(Blueprint)
│   │   ├── __init__.py
│   │   ├── auth.py         # 登録・ログイン・ログアウト・アカウント削除
│   │   ├── memo.py         # メモの一覧・作成・編集・削除
│   │   ├── reminder.py     # 通知対象を返すAPI
│   │   └── trash.py        # ゴミ箱
│   ├── static
│   │   ├── css/style.css
│   │   └── js/reminder.js
│   ├── templates/          # HTMLテンプレート
│   ├── __init__.py         # アプリの初期化と設定
│   ├── config.py           # 定数の定義
│   ├── database.py         # DB接続
│   ├── extensions.py       # レート制限の設定
│   ├── forms.py            # 入力フォームとバリデーション
│   └── models.py           # テーブル定義
├── alembic.ini
├── compose.yml
├── Dockerfile
├── requirements-prod.txt
├── requirements.txt
├── wsgi.py                 # Gunicorn用の起点
├── .env.example            # 環境変数の見本
└── README.md               # 本ドキュメント
```

## 主な機能
1. ユーザー管理 ([`reminder_app/routes/auth.py`](./reminder_app/routes/auth.py)):  
ユーザー登録、ログイン、ログアウト、アカウント削除を各ユーザーが行います。
2. メモ管理 ([`reminder_app/routes/memo.py`](./reminder_app/routes/memo.py)):  
メモの作成、一覧表示、編集、削除を行います。通知日時はメモごとに1件設定できます。
3. ゴミ箱 ([`reminder_app/routes/trash.py`](./reminder_app/routes/trash.py)):  
削除したメモの復元、完全削除、ゴミ箱を空にする操作ができます。
4. リマインダー通知 ([`reminder_app/routes/reminder.py`](./reminder_app/routes/reminder.py)):  
画面を開いている間、ブラウザが定期的にサーバーへ問い合わせ、通知日時を過ぎたメモをデスクトップ通知で知らせます。

## 使用技術
|項目|使用技術・環境|
|---|---|
|開発支援（AI）|ChatGPT、Claude|
|プログラミング言語|Python 3.13|
|Webフレームワーク|Flask 3.1|
|データベース|MySQL|
|ORM・マイグレーション|SQLAlchemy 2.1、Alembic|
|認証・セキュリティ|Flask-Login、Flask-WTF（CSRF対策）、Flask-Limiter|
|入力フォーム・バリデーション|WTForms|
|画面|Jinja2、Bootstrap 5（Bootstrap-Flask）|
|実行環境|Docker、Gunicorn、NGINX|
|開発環境|Windows / PyCharm|

## 全体の流れ
```mermaid
flowchart LR
    B[ブラウザ]
    subgraph Docker
        N[NGINX]
        subgraph App[Gunicorn + Flask]
            R[routes]
        end
    end
    DB[(MySQL<br>ホストPC)]

    B -- "画面操作" --> N
    B -- "定期的に通知を確認" --> N
    N --> R
    R -- "SQLAlchemy" --> DB
    R -- "HTML / JSON" --> N
    N --> B
```

## 工夫した点
#### 基本的なセキュリティ対策
ログインパスワードのハッシュ化、CSRF対策、ログイン試行回数の制限を入れています。<br>MySQLのアカウント情報やCSRFプロテクトに使用するシークレットキーなどは環境変数（`.env`）で管理し、コードから切り離しています。

#### 論理削除なので取り返しがつく
メモ一覧ページからの削除操作は論理削除とし、ゴミ箱に移すようにしました。

#### リマインダー機能
ブラウザの定期問い合わせ（ポーリング）とデスクトップ通知を組み合わせ、別作業中でも予定に気づけるようにしました。

## 苦労した点・学んだこと
タスク量が膨大になってしまい、一人でこなすことができるか不安でした。タスクを細分化してスプレッドシートにまとめて管理したり、<br>ガントチャートを作って進捗状況を視覚的に把握できるようにしてモチベーションの維持に努めました。

## 今後の改善
- 繰り返し通知機能を実装する。
- 「月末」などの変数も繰り返し通知の対象にできるようにする。

## 起動手順
MySQLが起動していることが前提です。

1. データベースとユーザーを作成してください
   ```sql
   CREATE DATABASE flask_memo_public CHARACTER SET utf8mb4;
   CREATE USER 'your_db_user'@'localhost' IDENTIFIED BY 'your_db_password';
   GRANT ALL PRIVILEGES ON flask_memo_public.* TO 'your_db_user'@'localhost';
   ```
2. `.env.example`を`.env`にコピーして、値を書き換えてください

### ローカル起動（Windows PowerShell）
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
flask --app reminder_app run --debug
```
http://127.0.0.1:5000 を開きます（開発用のデバッグモードです）。

### Docker起動
```powershell
docker compose build
docker compose run --rm app alembic upgrade head
docker compose up -d
```
http://localhost:8080 を開きます。DB接続が拒否される場合は、DBユーザーの接続元の設定を確認してください。

## 注意事項
このリポジトリは学習成果の公開用に整理したバージョンです。
