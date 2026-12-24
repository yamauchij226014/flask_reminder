from datetime import datetime

from flask import Blueprint, jsonify
from flask_login import login_required, current_user
from sqlalchemy import select
from sqlalchemy.orm import contains_eager

from reminder_app.database import Session
from reminder_app.models import Memo, Reminder

reminder_bp = Blueprint("reminder", __name__)

# リマインダーチェック機構
@reminder_bp.route('/api/check_reminders', methods=['POST'])
@login_required
def check_reminders():
    now = datetime.now()

    # ログインユーザーの条件に合う未通知リマインダーを検索
    stmt = (
        select(Reminder)
        .join(Memo, Reminder.memo_id == Memo.id)
        .options(contains_eager(Reminder.memo))
        .where(
            Memo.writer == current_user.unum,
            Memo.is_deleted.is_(False),
            Reminder.is_enabled.is_(True),
            Reminder.notified_at.is_(None),
            Reminder.remind_at <= now
        )
        .with_for_update(skip_locked=True)
    )
    due_reminders = Session.scalars(stmt).all()

    results = []
    for r in due_reminders:
        results.append({
            'id': r.id,
            'title': r.memo.title,
            'body': r.memo.body or ''
        })
        # 二重通知を防ぐため、通知完了日時を記録
        r.notified_at = now
        r.is_enabled = False

    # DBを更新
    if due_reminders:
        Session.commit()

    return jsonify(results)
