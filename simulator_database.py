#!/usr/bin/env python3
"""
お風呂シミュレーター用SQLiteデータベース

シミュレーターの状態履歴を永続化するための軽量データベース。
Djangoのデータベースとは独立した、シミュレーター専用データベース。
"""

import sqlite3
import threading
from typing import List, Dict
from pathlib import Path


class SimulatorDatabase:
    """シミュレーター用SQLiteデータベース管理クラス"""

    def __init__(self, db_path: str = "simulator.db"):
        self.db_path = Path(db_path)
        self.lock = threading.Lock()
        self._initialize_database()

    def _initialize_database(self):
        """データベースとテーブルを初期化"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            try:
                cursor = conn.cursor()

                # 状態履歴テーブルを作成
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS state_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        from_state TEXT NOT NULL,
                        to_state TEXT NOT NULL,
                        timestamp TEXT NOT NULL,
                        duration_seconds INTEGER NOT NULL,
                        triggered_by TEXT NOT NULL DEFAULT 'auto',
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # インデックスを作成（パフォーマンス向上）
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_state_logs_timestamp 
                    ON state_logs(timestamp DESC)
                """)

                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_state_logs_created_at 
                    ON state_logs(created_at DESC)
                """)

                conn.commit()
                print(f"✅ シミュレーターデータベース初期化完了: {self.db_path}")

            finally:
                conn.close()

    def add_state_log(
        self,
        from_state: str,
        to_state: str,
        timestamp: str,
        duration_seconds: int,
        triggered_by: str = "auto",
    ):
        """状態変化ログを追加"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            try:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO state_logs 
                    (from_state, to_state, timestamp, duration_seconds, triggered_by)
                    VALUES (?, ?, ?, ?, ?)
                """,
                    (from_state, to_state, timestamp, duration_seconds, triggered_by),
                )

                conn.commit()
                log_id = cursor.lastrowid
                print(
                    f"📝 状態ログを保存: {from_state} → {to_state} ({triggered_by}) [ID: {log_id}]"
                )
                return log_id

            finally:
                conn.close()

    def get_state_logs(self, limit: int = 20) -> List[Dict]:
        """状態変化履歴を取得（最新順）"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            try:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT from_state, to_state, timestamp, duration_seconds, triggered_by, created_at
                    FROM state_logs 
                    ORDER BY created_at DESC 
                    LIMIT ?
                """,
                    (limit,),
                )

                rows = cursor.fetchall()

                # 辞書形式に変換
                logs = []
                for row in rows:
                    logs.append(
                        {
                            "from_state": row[0],
                            "to_state": row[1],
                            "timestamp": row[2],
                            "duration_seconds": row[3],
                            "triggered_by": row[4],
                            "created_at": row[5],
                        }
                    )

                return logs

            finally:
                conn.close()

    def get_log_count(self) -> int:
        """総ログ件数を取得"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM state_logs")
                return cursor.fetchone()[0]
            finally:
                conn.close()

    def cleanup_old_logs(self, keep_count: int = 1000):
        """古いログを削除（指定件数を超えた分）"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            try:
                cursor = conn.cursor()

                # 現在の件数をチェック
                cursor.execute("SELECT COUNT(*) FROM state_logs")
                total_count = cursor.fetchone()[0]

                if total_count > keep_count:
                    # 古いレコードを削除
                    cursor.execute(
                        """
                        DELETE FROM state_logs 
                        WHERE id NOT IN (
                            SELECT id FROM state_logs 
                            ORDER BY created_at DESC 
                            LIMIT ?
                        )
                    """,
                        (keep_count,),
                    )

                    deleted_count = cursor.rowcount
                    conn.commit()

                    if deleted_count > 0:
                        print(f"🗑️  古い状態ログを削除: {deleted_count}件")

            finally:
                conn.close()

    def get_state_statistics(self) -> Dict:
        """状態遷移の統計情報を取得"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            try:
                cursor = conn.cursor()

                # 状態別の遷移回数
                cursor.execute("""
                    SELECT to_state, COUNT(*) as count
                    FROM state_logs 
                    GROUP BY to_state 
                    ORDER BY count DESC
                """)
                state_counts = dict(cursor.fetchall())

                # トリガー別の遷移回数
                cursor.execute("""
                    SELECT triggered_by, COUNT(*) as count
                    FROM state_logs 
                    GROUP BY triggered_by
                """)
                trigger_counts = dict(cursor.fetchall())

                # 最新のログ
                cursor.execute("""
                    SELECT timestamp FROM state_logs 
                    ORDER BY created_at DESC 
                    LIMIT 1
                """)
                latest_log = cursor.fetchone()
                latest_timestamp = latest_log[0] if latest_log else None

                return {
                    "total_transitions": sum(state_counts.values()),
                    "state_counts": state_counts,
                    "trigger_counts": trigger_counts,
                    "latest_timestamp": latest_timestamp,
                }

            finally:
                conn.close()

    def close(self):
        """データベース接続をクリーンアップ"""
        # SQLiteの場合、特別なクリーンアップは不要
        pass


# グローバルインスタンス（シングルトン）
_db_instance = None
_db_lock = threading.Lock()


def get_simulator_database() -> SimulatorDatabase:
    """シミュレーターデータベースのシングルトンインスタンスを取得"""
    global _db_instance

    if _db_instance is None:
        with _db_lock:
            if _db_instance is None:
                _db_instance = SimulatorDatabase()

    return _db_instance
