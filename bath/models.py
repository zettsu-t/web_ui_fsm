# 従来のSQLiteモデルは削除されました
# JSONメッセージパッシングに変更したため、これらのモデルは不要になりました
#
# 以下のファイルで状態管理を行っています:
# - bath_message_handler.py: JSONファイルベースのメッセージハンドラー
# - bath_state.json: 現在の状態
# - bath_command.json: UI操作コマンド
# - bath_log.json: 状態遷移履歴

# Django管理画面で確認できるよう、モデルを残しています（使用されません）
from django.db import models


class BathStatus(models.Model):
    """従来のSQLiteベースの状態モデル（現在は使用されていません）"""

    STATE_CHOICES = [
        ("Empty", "空"),
        ("PrepareToFill", "給湯開始待ち"),
        ("Filling", "給湯中"),
        ("Heating", "加熱中"),
        ("Ready", "適温"),
        ("PrepareToDrain", "排水開始待ち"),
        ("Draining", "排水中"),
    ]

    state = models.CharField(
        max_length=20, choices=STATE_CHOICES, default="Empty", verbose_name="状態"
    )
    updated_at = models.DateTimeField(auto_now=True, verbose_name="最終更新時刻")

    class Meta:
        verbose_name = "お風呂状態（旧：SQLite版）"
        verbose_name_plural = "お風呂状態（旧：SQLite版）"

    def __str__(self):
        return f"{self.get_state_display()} ({self.updated_at})"


class BathStateLog(models.Model):
    """従来のSQLiteベースのログモデル（現在は使用されていません）"""

    STATE_CHOICES = BathStatus.STATE_CHOICES

    from_state = models.CharField(
        max_length=20, choices=STATE_CHOICES, verbose_name="遷移前の状態"
    )
    to_state = models.CharField(
        max_length=20, choices=STATE_CHOICES, verbose_name="遷移後の状態"
    )
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="遷移発生時刻")
    duration_seconds = models.IntegerField(
        default=0, verbose_name="前状態の継続時間（秒）"
    )

    class Meta:
        verbose_name = "お風呂状態変化履歴（旧：SQLite版）"
        verbose_name_plural = "お風呂状態変化履歴（旧：SQLite版）"
        ordering = ["-timestamp"]

    def __str__(self):
        return f"{self.get_from_state_display()} → {self.get_to_state_display()} ({self.timestamp})"
