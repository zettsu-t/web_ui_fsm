#!/usr/bin/env python3
"""
お風呂システム用JSONメッセージハンドラー

SQLiteデータベースの代わりにJSONファイルを使って
シミュレーターとDjangoアプリ間の状態共有を行います。
"""

import json
import threading
import os
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List


class BathMessageHandler:
    """お風呂システム用JSONメッセージハンドラー"""

    STATE_CHOICES = [
        ("Empty", "空"),
        ("PrepareToFill", "給湯開始待ち"),
        ("Filling", "給湯中"),
        ("Heating", "加熱中"),
        ("Ready", "適温"),
        ("PrepareToDrain", "排水開始待ち"),
        ("Draining", "排水中"),
    ]

    def __init__(self, base_dir: Optional[Path] = None):
        if base_dir is None:
            # Docker環境では/sharedディレクトリを使用
            if os.path.exists("/shared"):
                base_dir = Path("/shared")
            else:
                base_dir = Path(__file__).resolve().parent

        self.base_dir = base_dir
        self.state_file = self.base_dir / "bath_state.json"
        self.command_file = self.base_dir / "bath_command.json"
        self.log_file = self.base_dir / "bath_log.json"

        self._lock = threading.Lock()
        self._ensure_files_exist()

    def _ensure_files_exist(self):
        """必要なJSONファイルが存在することを確認"""
        # 状態ファイル
        if not self.state_file.exists():
            self._write_json(
                self.state_file,
                {"state": "Empty", "updated_at": datetime.now().isoformat()},
            )

        # コマンドファイル
        if not self.command_file.exists():
            self._write_json(
                self.command_file,
                {"command": None, "timestamp": None, "processed": True},
            )

        # ログファイル
        if not self.log_file.exists():
            self._write_json(self.log_file, {"logs": []})

    def _read_json(self, file_path: Path) -> Dict[str, Any]:
        """JSONファイルを安全に読み取り"""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _write_json(self, file_path: Path, data: Dict[str, Any]):
        """JSONファイルを安全に書き込み"""
        with self._lock:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

    def get_current_state(self) -> Dict[str, Any]:
        """現在の状態を取得"""
        return self._read_json(self.state_file)

    def update_state(self, new_state: str, log_previous: bool = True):
        """状態を更新"""
        current_data = self.get_current_state()
        previous_state = current_data.get("state", "Empty")
        previous_updated_at = current_data.get("updated_at")

        if previous_state != new_state and log_previous:
            self._add_state_log(previous_state, new_state, previous_updated_at)

        new_data = {"state": new_state, "updated_at": datetime.now().isoformat()}
        self._write_json(self.state_file, new_data)

    def _add_state_log(
        self, from_state: str, to_state: str, previous_updated_at: Optional[str]
    ):
        """状態変化履歴を追加"""
        log_data = self._read_json(self.log_file)
        logs = log_data.get("logs", [])

        # 継続時間を計算
        duration_seconds = 0
        if previous_updated_at:
            try:
                previous_time = datetime.fromisoformat(previous_updated_at)
                duration_seconds = int((datetime.now() - previous_time).total_seconds())
            except ValueError:
                pass

        log_entry = {
            "from_state": from_state,
            "to_state": to_state,
            "timestamp": datetime.now().isoformat(),
            "duration_seconds": duration_seconds,
        }

        logs.insert(0, log_entry)  # 最新を先頭に

        # 最新100件まで保持
        logs = logs[:100]

        self._write_json(self.log_file, {"logs": logs})

    def get_state_logs(self, limit: int = 10) -> List[Dict[str, Any]]:
        """状態変化履歴を取得"""
        log_data = self._read_json(self.log_file)
        logs = log_data.get("logs", [])
        return logs[:limit]

    def send_command(self, command: str):
        """コマンドを送信（Djangoからシミュレーターへ）"""
        command_data = {
            "command": command,
            "timestamp": datetime.now().isoformat(),
            "processed": False,
        }
        self._write_json(self.command_file, command_data)

    def get_command(self) -> Optional[Dict[str, Any]]:
        """コマンドを取得（シミュレーター側）"""
        command_data = self._read_json(self.command_file)

        if not command_data.get("processed", True) and command_data.get("command"):
            return command_data
        return None

    def mark_command_processed(self):
        """コマンドを処理済みにマーク"""
        command_data = self._read_json(self.command_file)
        command_data["processed"] = True
        self._write_json(self.command_file, command_data)

    def get_state_display(self, state: str) -> str:
        """状態表示名を取得"""
        state_dict = dict(self.STATE_CHOICES)
        return state_dict.get(state, state)

    def get_state_message(self, state: str) -> str:
        """状態メッセージを取得"""
        messages = {
            "Empty": "お風呂は空です",
            "PrepareToFill": "給湯を始めます...",
            "Filling": "給湯中です...",
            "Heating": "加熱中です...",
            "Ready": "お風呂の準備ができました",
            "PrepareToDrain": "排水を始めます...",
            "Draining": "排水中です...",
        }
        return messages.get(state, "不明な状態")


# シングルトンインスタンス
bath_handler = BathMessageHandler()
