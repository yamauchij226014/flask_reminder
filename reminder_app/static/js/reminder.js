// currentScript は必ずファイルの先頭（イベントの外）で取得する
const checkRemindersUrl = document.currentScript.dataset.checkUrl;

document.addEventListener('DOMContentLoaded', () => {
    const csrfToken = document.querySelector('meta[name="csrf-token"]').content;
    const notificationButton = document.getElementById('enable-notifications');
    let isChecking = false;

    async function checkReminders() {
        if (!('Notification' in window) ||
            Notification.permission !== 'granted') return;
        if (isChecking) return;
        isChecking = true;

        try {
            const response = await fetch(checkRemindersUrl, {
                method: 'POST',
                headers: {'X-CSRFToken': csrfToken}
            });

            if (!response.ok) {
                console.error('リマインダー取得エラー:', response.status);
                return;
            }

            const reminders = await response.json();

            if (!Array.isArray(reminders)) {
                console.error('想定外のレスポンス形式:', reminders);
                return;
            }

            reminders.forEach(item => {
                new Notification(`🔔 ${item.title || 'タイトルなし'}`, {
                    body: item.body
                });
            });
        } catch (error) {
            console.error('リマインダーチェックエラー:', error);
        } finally {
            isChecking = false;
        }
    }

    if (notificationButton) {
        notificationButton.addEventListener('click', async () => {
            if (!('Notification' in window)) {
                alert('このブラウザは通知に対応していません。');
                return;
            }

            const permission = await Notification.requestPermission();

            if (permission === 'granted') {
                new Notification('通知テスト', {body: '通知が有効になりました！'});
                checkReminders();
            } else {
                alert('通知が許可されていません。');
            }
        });
    }

    setInterval(checkReminders, 10000);
    checkReminders();
});