from flask import Blueprint, render_template, request, redirect, url_for
from flask_login import login_required, current_user
from sqlalchemy import select

from reminder_app.database import Session
from reminder_app.models import Memo

trash_bp = Blueprint("trash", __name__)

# ゴミ箱画面
@trash_bp.route('/trash', methods=['GET', 'POST'])
@login_required
def trash():
    deleted_memo = Session.scalars(
        select(Memo).where(Memo.writer == current_user.unum, Memo.is_deleted.is_(True))
    ).all()
    return render_template('trash.html', memo_list=deleted_memo)


# メモリストに復元
@trash_bp.route('/trash/restore', methods=['POST'])
@login_required
def restore_selected():
    ids = request.form.getlist('ids', type=int)
    if ids:
        memos = Session.scalars(
            select(Memo).where(Memo.id.in_(ids),
                               Memo.writer == current_user.unum,
                               Memo.is_deleted.is_(True))
        ).all()
        for memo in memos:
            memo.is_deleted = False
        Session.commit()
    return redirect(url_for('trash.trash'))


# 完全に削除
@trash_bp.route('/trash/purge', methods=['POST'])
@login_required
def purge_selected():
    ids = request.form.getlist('ids', type=int)
    if ids:
        memos = Session.scalars(
            select(Memo).where(Memo.id.in_(ids),
                               Memo.writer == current_user.unum,
                               Memo.is_deleted.is_(True))
        ).all()
        for memo in memos:
            Session.delete(memo)
        Session.commit()
    return redirect(url_for('trash.trash'))


#ゴミ箱を空にする
@trash_bp.route('/trash/purge-all', methods=['POST'])
@login_required
def purge_all():
    memos = Session.scalars(
        select(Memo).where(Memo.writer == current_user.unum,
                           Memo.is_deleted.is_(True))
    ).all()
    for memo in memos:
        Session.delete(memo)
    Session.commit()
    return redirect(url_for('trash.trash'))