from datetime import datetime

from flask_login import UserMixin
from sqlalchemy import (
    text, Text, ForeignKey, String, DateTime, Index
)
from sqlalchemy.orm import (
    DeclarativeBase, Mapped, mapped_column, relationship
)

class Base(DeclarativeBase):
    pass

class User(UserMixin, Base):
    __tablename__ = 'user'
    unum: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    userid: Mapped[str] = mapped_column(String(50), unique=True)
    password: Mapped[str] = mapped_column(Text)

    def get_id(self):
        return str(self.unum)


class Memo(Base):
    __tablename__ = 'memo'
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str | None] = mapped_column(Text)
    body: Mapped[str | None] = mapped_column(Text)
    writer: Mapped[int] = mapped_column(ForeignKey('user.unum', ondelete='CASCADE'))
    is_deleted: Mapped[bool] = mapped_column(default=False, server_default=text("0"))

    reminders: Mapped[list["Reminder"]] = relationship(
        back_populates="memo",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Reminder(Base):
    __tablename__ = 'reminder'
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    memo_id: Mapped[int] = mapped_column(ForeignKey('memo.id', ondelete='CASCADE'))
    remind_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(default=True, server_default=text("1"), nullable=False)
    notified_at: Mapped[datetime | None] = mapped_column(DateTime)

    memo: Mapped["Memo"] = relationship(back_populates="reminders")

    __table_args__ = (
        Index('idx_reminder_due', 'is_enabled', 'notified_at', 'remind_at'),
    )