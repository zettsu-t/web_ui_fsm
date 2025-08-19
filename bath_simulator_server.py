#!/usr/bin/env python3
"""
お風呂シミュレーターサーバー - HTTP API版

シミュレーター機能とHTTPサーバーを組み合わせ、
Webアプリとネットワーク経由でメッセージパッシングを行います。
"""

import time
import random
import signal
import logging
import threading
from datetime import datetime
from typing import Dict, List, Optional
from flask import Flask, jsonify, request
from threading import Lock
from simulator_database import get_simulator_database
import atexit


class BathSimulatorState:
    """お風呂シミュレーターの状態管理"""

    STATE_CHOICES = {
        "Empty": "空",
        "PrepareToFill": "給湯開始待ち",
        "Filling": "給湯中",
        "Heating": "加熱中",
        "Ready": "適温",
        "PrepareToDrain": "排水開始待ち",
        "Draining": "排水中",
    }

    STATE_AUTO_TRANSITIONS = {
        "Empty": "Empty",
        "PrepareToFill": "Filling",
        "Filling": "Heating",
        "Heating": "Ready",
        "Ready": "Ready",
        "PrepareToDrain": "Draining",
        "Draining": "Empty",
    }

    def __init__(self):
        self.current_state = "Empty"
        self.updated_at = datetime.now()
        self.pending_command = None
        self.lock = Lock()
        # SQLiteデータベースを初期化
        self.db = get_simulator_database()

    def get_current_status(self) -> Dict:
        """現在の状態を取得"""
        with self.lock:
            return {
                "state": self.current_state,
                "state_display": self.STATE_CHOICES[self.current_state],
                "state_message": self._get_state_message(self.current_state),
                "updated_at": self.updated_at.isoformat(),
                "can_start_filling": self.current_state == "Empty",
                "can_drain": self.current_state == "Ready",
            }

    def get_state_logs(self, limit: int = 10) -> List[Dict]:
        """状態遷移履歴を取得"""
        # SQLiteから履歴を取得（ロック不要、データベース側でスレッドセーフ）
        return self.db.get_state_logs(limit)

    def _update_state_unlocked(self, new_state: str, triggered_by: str = "auto"):
        """with self.lock ブロック内から状態を更新"""
        if self.current_state != new_state:
            # 時間を計算
            now = datetime.now()
            duration = (now - self.updated_at).total_seconds()
            timestamp = now.isoformat()

            # SQLiteデータベースに履歴を保存
            self.db.add_state_log(
                from_state=self.current_state,
                to_state=new_state,
                timestamp=timestamp,
                duration_seconds=int(duration),
                triggered_by=triggered_by,
            )

            # 状態更新
            old_state = self.current_state
            self.current_state = new_state
            self.updated_at = now

            # ログ出力（シグナルハンドラから呼ばれる可能性があるため注意）
            try:
                logger = logging.getLogger(__name__)
                logger.info(f"🔄 状態変更: {old_state} → {new_state} ({triggered_by})")
            except Exception:
                pass  # ログ出力に失敗しても状態変更は継続

            # 定期的に古いログをクリーンアップ（1000件を超えた場合）
            if triggered_by == "auto":  # 自動遷移時のみクリーンアップ実行
                try:
                    self.db.cleanup_old_logs(keep_count=1000)
                except Exception as e:
                    logger = logging.getLogger(__name__)
                    logger.warning(f"⚠️ ログクリーンアップエラー: {e}")

    def update_state(self, new_state: str, triggered_by: str = "auto"):
        """状態を更新"""
        with self.lock:
            return self._update_state_unlocked(new_state, triggered_by)

    def send_command(self, command: str) -> bool:
        """コマンドを受信して処理"""
        with self.lock:
            if command == "start_filling" and self.current_state == "Empty":
                self.pending_command = "start_filling"
                return True
            elif command == "start_draining" and self.current_state == "Ready":
                self.pending_command = "start_draining"
                return True
            else:
                return False

    def process_pending_command(self):
        """保留中のコマンドを処理"""
        with self.lock:
            if self.pending_command == "start_filling":
                self._update_state_unlocked("PrepareToFill", "command")
                self.pending_command = None
                return True
            elif self.pending_command == "start_draining":
                self._update_state_unlocked("PrepareToDrain", "command")
                self.pending_command = None
                return True
            return False

    def get_next_auto_state(self) -> Optional[str]:
        """自動遷移の次の状態を取得"""
        return self.STATE_AUTO_TRANSITIONS.get(self.current_state)

    def _get_state_message(self, state: str) -> str:
        """状態メッセージを取得"""
        messages = {
            "Empty": "お風呂は空です",
            "PrepareToFill": "給湯開始待ち",
            "Filling": "給湯中です...",
            "Heating": "加熱中です...",
            "Ready": "お風呂の準備ができました",
            "PrepareToDrain": "排水開始待ち",
            "Draining": "排水中です...",
        }
        return messages.get(state, "不明な状態")


class BathSimulatorServer:
    """お風呂シミュレーターHTTPサーバー"""

    # 安定状態と、事実上無限の継続時間
    STABLE_STATES = set(["Empty", "Ready"])
    WAIT_INFINITE_SECONDS = 1000000

    def __init__(self, port: int = 5000):
        self.port = port
        self.state = BathSimulatorState()
        self.app = Flask(__name__)
        self.running = False
        self._shutdown_requested = False

        # ログ設定
        self.logger = logging.getLogger(__name__)

        # APIエンドポイントを設定
        self._setup_routes()

        # シミュレーションスレッド
        self.simulation_thread = None

        # シグナルハンドラーを設定
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        # 終了時クリーンアップを登録
        atexit.register(self._atexit_handler)

    def _setup_routes(self):
        """APIルートを設定"""

        @self.app.route("/status", methods=["GET"])
        def get_status():
            """現在の状態を取得"""
            return jsonify(self.state.get_current_status())

        @self.app.route("/logs", methods=["GET"])
        def get_logs():
            """状態変化履歴を取得"""
            limit = request.args.get("limit", 10, type=int)
            return jsonify({"logs": self.state.get_state_logs(limit)})

        @self.app.route("/commands", methods=["POST"])
        def send_command():
            """コマンドを送信"""
            data = request.get_json()
            if not data or "command" not in data:
                return jsonify(
                    {"success": False, "message": "コマンドが指定されていません"}
                ), 400

            command = data["command"]
            success = self.state.send_command(command)

            if success:
                return jsonify(
                    {"success": True, "message": f'コマンド "{command}" を受信しました'}
                )
            else:
                return jsonify(
                    {
                        "success": False,
                        "message": f'コマンド "{command}" は現在実行できません',
                    }
                )

        @self.app.route("/health", methods=["GET"])
        def health_check():
            """ヘルスチェック"""
            return jsonify(
                {"status": "healthy", "timestamp": datetime.now().isoformat()}
            )

        @self.app.route("/statistics", methods=["GET"])
        def get_statistics():
            """状態遷移の統計情報を取得"""
            try:
                stats = self.state.db.get_state_statistics()
                return jsonify(stats)
            except Exception as e:
                return jsonify({"error": str(e)}), 500

    def _simulation_loop(self):
        """シミュレーションループ（別スレッドで実行）"""
        self.logger.info("🛁 シミュレーションループ開始")

        while self.running:
            try:
                # 保留中のコマンドを処理
                if self.state.process_pending_command():
                    time.sleep(1)  # コマンド処理後は少し待機
                    continue

                # 自動状態遷移
                next_state = self.state.get_next_auto_state()
                current_state = self.state.current_state

                if next_state and next_state != current_state:
                    # 自動遷移が必要（現在の状態と次の状態が異なる）
                    wait_time = random.randint(3, 10)
                    self.logger.info(
                        f"⏱️  {wait_time}秒後に自動遷移: {current_state} → {next_state}"
                    )

                    # 待機時間中もコマンドをチェック
                    for _ in range(wait_time):
                        if not self.running:
                            break
                        if self.state.process_pending_command():
                            break
                        time.sleep(1)

                    # 状態が変わっていなければ自動遷移を実行
                    if self.running and self.state.current_state == current_state:
                        self.state.update_state(next_state, "auto")
                else:
                    # 自動遷移不要または安定状態
                    time.sleep(1)

            except Exception as e:
                self.logger.error(f"❌ シミュレーションエラー: {e}")
                time.sleep(1)

        self.logger.info("🛑 シミュレーションループ終了")

    def _signal_handler(self, signum, frame):
        """シグナル受信時の処理"""
        # signal handlerでは最小限の処理のみ
        self._shutdown_requested = True
        self.running = False

    def _atexit_handler(self):
        """プロセス終了時のクリーンアップ"""
        if self.running:
            try:
                self.stop()
            except Exception:
                pass  # 終了時エラーは無視

    def start(self):
        """サーバーを起動"""
        self.logger.info(f"🚀 お風呂シミュレーターサーバー起動 (Port: {self.port})")

        self.running = True

        # シミュレーションスレッドを開始
        self.simulation_thread = threading.Thread(
            target=self._simulation_loop, daemon=True
        )
        self.simulation_thread.start()

        # Flaskサーバー起動
        try:
            # Flask組み込みサーバーの代わりにwerkzeugを直接使用
            from werkzeug.serving import make_server

            server = make_server("0.0.0.0", self.port, self.app, threaded=True)

            # サーバー終了の監視スレッドを開始
            def shutdown_monitor():
                while self.running and not self._shutdown_requested:
                    time.sleep(0.1)
                server.shutdown()

            shutdown_thread = threading.Thread(target=shutdown_monitor, daemon=True)
            shutdown_thread.start()

            self.logger.info(" * Running on all addresses (0.0.0.0)")
            self.logger.info(f" * Running on http://127.0.0.1:{self.port}")
            self.logger.info(" * Press CTRL+C to quit")

            server.serve_forever()

        except KeyboardInterrupt:
            if not self._shutdown_requested:
                self.logger.info("\n📳 キーボード中断を受信")
        except Exception as e:
            self.logger.error(f"Flask サーバーエラー: {e}")
        finally:
            # 確実にstop処理を実行
            if self.running:
                self.stop()

    def stop(self):
        """サーバーを停止"""
        if not self.running:
            return  # 既に停止中の場合は何もしない

        self.logger.info("🛑 シミュレーターサーバー停止中...")
        self.running = False

        if self.simulation_thread and self.simulation_thread.is_alive():
            self.logger.info("⏱️  シミュレーションスレッドの終了を待っています...")
            self.simulation_thread.join(timeout=3)
            if self.simulation_thread.is_alive():
                self.logger.warning("⚠️  シミュレーションスレッドがタイムアウトしました")

        self.logger.info("✅ シミュレーターサーバーが正常停止しました")


def main():
    """メイン関数"""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
    )
    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("🛁 お風呂シミュレーターサーバー（HTTP API版）")
    logger.info("=" * 60)

    # サーバーを起動
    server = BathSimulatorServer(port=5000)

    try:
        server.start()
    except KeyboardInterrupt:
        if not server._shutdown_requested:
            logger.info("\n📢 終了要求を受信しました")
    except Exception as e:
        logger.error(f"\n❌ サーバー実行中にエラーが発生: {e}")
    finally:
        server.stop()


if __name__ == "__main__":
    main()
