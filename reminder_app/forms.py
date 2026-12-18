from wtforms import Form
from wtforms.fields import StringField, PasswordField, SubmitField, TextAreaField, DateTimeField, BooleanField
from wtforms.validators import DataRequired, Regexp, Optional, Length

class SignupForm(Form):
    userid = StringField(
        'ユーザーID',
        validators=[
            DataRequired(),
            Regexp(
                r'^[0-9a-zA-Z!@#$%^&*]+$',
                message='半角英数字と記号(!@#$%^&*)で入力してください。'
            )
        ]
    )

    password = PasswordField(
        'パスワード',
        validators=[
            DataRequired(),
            Regexp(
                r'^[0-9a-zA-Z!@#$%^&*]+$',
                message='半角英数字と記号(!@#$%^&*)で入力してください。'
            ),
            Length(4, 16)
        ]
    )

    submit = SubmitField('登録')


class LoginForm(Form):
    userid = StringField(
        'ユーザーID',
        validators=[DataRequired()]
    )

    password = PasswordField(
        'パスワード',
        validators=[DataRequired()]
    )

    submit = SubmitField('ログイン')


class MemoForm(Form):
    title = StringField('タイトル')
    body = TextAreaField('内容')
    submit = SubmitField('登録')
    datetime = DateTimeField('通知日時', validators=[Optional()], format='%Y-%m-%dT%H:%M')
    is_enabled = BooleanField('通知を有効にする')

    def validate(self, extra_validators=None):
        # まず各フィールドの個別バリデーション
        if not super().validate(extra_validators):
            return False

        # 件名と内容が両方とも空(空白のみ含む)なら不可
        title = (self.title.data or '').strip()
        body = (self.body.data or '').strip()
        if not title and not body:
            self.body.errors.append('タイトルか内容のどちらかを入力してください')
            return False

        # 空白のみの場合はNoneに統一
        self.title.data = title or None
        self.body.data = body or None

        return True