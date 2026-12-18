from datetime import datetime

from flask import Blueprint, render_template, request, redirect, abort, url_for
from flask_login import login_required, current_user
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from reminder_app.database import Session
from reminder_app.models import Memo, Reminder
from reminder_app.forms import MemoForm

memo_bp = Blueprint("memo", __name__)

# トップ画面
@memo_bp.route('/')
@login_required
def top():
    #リレーションシップの使用
    memo_list = Session.scalars(
        select(Memo)
        .where(Memo.writer == current_user.unum, Memo.is_deleted == False)
        .options(selectinload(Memo.reminders))
    ).all()
    return render_template('index.html', memo_list=memo_list)


# 新規メモ投稿
@memo_bp.route("/regist", methods=['GET', 'POST'])
@login_required
def regist():
    form = MemoForm(request.form)
    if request.method == 'POST' and form.validate():
        # 通知日時をチェックする(エラーならDBには何も書かない)
        remind_at = form.datetime.data
        if remind_at and remind_at <= datetime.now():
            form.datetime.errors.append('未来の日時を指定してください。')
        else:
            # 画面からの登録情報の取得
            new_post = Memo(writer=current_user.unum, title=form.title.data, body=form.body.data)
            Session.add(new_post)
            Session.flush()  # INSERT を送って new_post.id を確定する(コミットはまだ)

            if remind_at:  # 通知日時が未入力ならreminderテーブルに新規レコードは作らない
                Session.add(Reminder(memo_id=new_post.id, remind_at=form.datetime.data))

            Session.commit()

            return redirect(url_for('memo.top'))

    return render_template('regist.html', form=form)


@memo_bp.route("/<int:id>/edit", methods=['GET', 'POST'])
@login_required
def edit(id):
    """メモの編集画面。

    全体の流れ:
      GET  : 現在のメモ内容をフォームに入れて編集画面を表示する
      POST : 入力を検証 → 通知日時をチェック → DBを更新 → 一覧へ戻る
             (検証に失敗したら、入力内容とエラーを付けて編集画面を再表示する)

    リマインダー(通知)の前提:
      1つのメモにつきリマインダーは最大1件。reminders[0] を「そのメモの通知設定」として扱う。
    """
    # ------------------------------------------------------------
    # 1. フォームの準備
    # ------------------------------------------------------------
    # 送信されたフォームの値(request.form)をフォームオブジェクトに受け取る。
    # GET のときは request.form が空なので、フォームは空の状態になる
    # (初期値は、後ろの「GET時」の処理で自分で入れている)。
    form = MemoForm(request.form)

    # ------------------------------------------------------------
    # 2. 編集対象のメモをDBから取得
    # ------------------------------------------------------------
    # 次の3つを全て満たすメモだけを取得する。
    #   - id が一致する
    #   - 自分(ログイン中のユーザー)が書いたメモである
    #       → 他人のメモIDをURLに直接入れても編集できないようにするため
    #   - 削除済み(ゴミ箱)ではない
    # selectinload(Memo.reminders) は、メモと一緒にリマインダーも先にまとめて取得する指定。
    # 後で post.reminders に触れるたびにSQLが走る(N+1)のを避けられる。
    post = Session.scalar(
        select(Memo).where(
            Memo.id == id,
            Memo.writer == current_user.unum,
            Memo.is_deleted.is_(False)
        ).options(selectinload(Memo.reminders))
    )

    # 該当なし(存在しない/他人のメモ/削除済み)は404にする。
    # 「他人のメモは存在しない」ように見せ、メモの存在自体を悟られないようにしている。
    if post is None:
        abort(404)

    # ------------------------------------------------------------
    # 3. POST時: フォーム送信時の処理
    # ------------------------------------------------------------
    # form.validate() は、MemoForm に書いた入力チェック(必須・文字数など)を実行する。
    # 全て通ったときだけ、中の処理に進む。
    # (CSRFトークンの検査は、__init__.py の CSRFProtect が別途行っている)
    if request.method == 'POST' and form.validate():

        # フォームから、通知の有効/無効のチェックと通知日時を取り出す
        is_enabled = form.is_enabled.data
        remind_at = form.datetime.data

        # --- 通知日時のチェック(フォーム単体では判断できない、項目間の組み合わせの検証) ---
        # 「通知を有効にしている」のに、次のどちらかに当てはまる場合はエラーにする。
        #   ・日時が未入力        → いつ通知するのか分からない
        #   ・日時が現在以前      → 既に過ぎているので通知できない
        if (
                is_enabled
                and (
                remind_at is None
                or remind_at <= datetime.now()
        )
        ):
            # エラーメッセージを日時欄に付ける。
            # redirect も return もしないので、この if/else を抜けた後、
            # ページ末尾の render_template で「入力内容 + エラー表示」の編集画面が再表示される。
            form.datetime.errors.append(
                '現在より後の日時を指定するか、通知を無効化してください。'
            )

        else:
            # ----------------------------------------------------
            # 3-1. メモ本体(タイトル・本文)を更新
            # ----------------------------------------------------
            # 属性を書き換えるだけで、セッションが変更を検知する。
            # 実際のDB更新(UPDATE)は、後の Session.commit() で行われる。
            post.title = form.title.data
            post.body = form.body.data

            # ----------------------------------------------------
            # 3-2. リマインダーを更新（更新or新規作成or削除の分岐）
            # ----------------------------------------------------
            if remind_at is None:
                # 通知日時が空欄 → リマインダーのレコードを削除。
                # (有効のまま空欄の場合は、上のチェックでエラーになっているので、ここは「無効 + 空欄」のみ)
                # 既存のものがあればコレクションから外して削除する(delete-orphan により DELETE される)。
                # なければ何もしない。
                post.reminders.clear()

            elif post.reminders:
                # ■ このメモに、既にリマインダーがある場合 → 内容を上書きする
                #   (1メモ1リマインダーの前提なので、先頭の [0] を使う)

                # 通知の有効/無効を反映
                post.reminders[0].is_enabled = is_enabled

                # 通知日時が変更された場合は、「通知済み」の記録を消す。
                # → 一度通知が出た後でも、新しい日時を設定すれば再度通知されるようにするため。
                if remind_at != post.reminders[0].remind_at:
                    post.reminders[0].notified_at = None

                # 通知日時を反映
                post.reminders[0].remind_at = remind_at

            else:
                # ■ このメモに、まだリマインダーがない場合 → 新規に作る
                new_reminder = Reminder(
                    memo_id=post.id,
                    remind_at=remind_at,
                    is_enabled=is_enabled
                )
                Session.add(new_reminder)

            # ----------------------------------------------------
            # 3-3. DBに確定して、一覧へ戻る
            # ----------------------------------------------------
            # メモ本体とリマインダーの変更を、1回のトランザクションでまとめて書き込む。
            Session.commit()
            return redirect(url_for('memo.top'))

    # ------------------------------------------------------------
    # 4. GET時: フォームの初期値を設定
    # ------------------------------------------------------------
    # 編集画面を開いたときに、現在のメモの内容がフォームに表示されるようにする。
    # POST のときはユーザーが入力した値を残したいので、GET のときだけ実行する。
    if request.method == 'GET':
        form.title.data = post.title
        form.body.data = post.body

        if post.reminders:
            # リマインダーがある場合: 現在の通知設定を表示
            # (チェックボックス用に、確実に True/False の値にしている)
            form.is_enabled.data = (
                True if post.reminders[0].is_enabled else False
            )
            form.datetime.data = post.reminders[0].remind_at
        else:
            # リマインダーがない場合: 通知「無効」・日時「空」で表示
            form.is_enabled.data = False
            form.datetime.data = None

    # GET時またはエラー発生時に編集画面を表示
    return render_template('edit.html', form=form, post=post)


@memo_bp.route("/<int:id>/delete", methods=['GET', 'POST'])
@login_required
def delete(id):
    post = Session.scalar(
        select(Memo).where(
            Memo.id == id,
            Memo.writer == current_user.unum,
            Memo.is_deleted.is_(False))
    )

    if post is None:
        abort(404)

    if request.method == 'POST':
        # 画面からの登録情報の取得
        # Session.delete(post)
        post.is_deleted = True
        Session.commit()
        return redirect(url_for('memo.top'))

    return render_template('delete.html', post=post)