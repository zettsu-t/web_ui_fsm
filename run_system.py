#!/usr/bin/env python3
"""
お風呂システム起動スクリプト

Djangoサーバーとお風呂シミュレーターを並列プロセスで実行し、
Web UIとお風呂が別PCで動作することを模擬します。
"""

import time
import signal
import logging
import subprocess
import threading
from pathlib import Path


class BathSystemRunner:
    """お風呂システムの並列プロセス管理"""

    def __init__(self):
        self.processes = {}
        self.base_dir = Path(__file__).resolve().parent
        self.running = True
        self._shutdown_event = threading.Event()

        # ログ設定
        logging.basicConfig(
            level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
        )
        self.logger = logging.getLogger(__name__)

        # シグナルハンドラーを設定
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """シグナル受信時の処理（Ctrl+C等）"""
        # signal handlerでは最小限の処理のみ
        self.running = False
        self._shutdown_event.set()

    def start_django_server(self):
        """Djangoサーバーを起動"""
        self.logger.info("🌐 Djangoサーバーを起動中...")

        django_cmd = ["uv", "run", "python", "manage.py", "runserver", "127.0.0.1:8000"]

        process = subprocess.Popen(django_cmd, cwd=self.base_dir)

        self.processes["django"] = process
        return process

    def start_bath_simulator(self):
        """お風呂シミュレーターを起動"""
        self.logger.info("🛁 お風呂シミュレーターサーバーを起動中...")

        simulator_cmd = ["uv", "run", "python", "bath_simulator_server.py"]

        process = subprocess.Popen(simulator_cmd, cwd=self.base_dir)

        self.processes["simulator"] = process
        return process

    def wait_for_django_ready(self, timeout=30):
        """Djangoサーバーの起動を待つ（シンプル版）"""
        self.logger.info("⏳ Djangoサーバーの起動を待っています...")

        # シンプルに固定時間待機
        time.sleep(3)

        # Djangoプロセスがまだ生きているかチェック
        django_process = self.processes.get("django")
        if django_process and django_process.poll() is None:
            self.logger.info("✅ Djangoサーバーが起動しました")
            return True
        else:
            self.logger.error("❌ Djangoサーバーの起動に失敗しました")
            return False

    def check_json_files(self):
        """JSONファイルの状態をチェック"""
        json_files = ["bath_state.json", "bath_command.json", "bath_log.json"]

        self.logger.info("\n📋 JSONファイルの状態:")
        for file_name in json_files:
            file_path = self.base_dir / file_name
            if file_path.exists():
                self.logger.info(f"  ✅ {file_name}: 存在")
            else:
                self.logger.warning(f"  ❌ {file_name}: 不存在")

    def stop_all(self):
        """すべてのプロセスを停止"""
        self.logger.info("\n🛑 すべてのプロセスを停止中...")

        for name, process in self.processes.items():
            if process and process.poll() is None:
                self.logger.info(f"  📢 {name}プロセスを終了中...")
                try:
                    process.terminate()
                    process.wait(timeout=5)
                    self.logger.info(f"  ✅ {name}プロセスが正常終了")
                except subprocess.TimeoutExpired:
                    self.logger.warning(f"  ⚠️ {name}プロセスを強制終了")
                    process.kill()
                except Exception as e:
                    self.logger.error(f"  ❌ {name}プロセス終了でエラー: {e}")

        self.processes.clear()
        self.logger.info("🏁 すべてのプロセスが停止しました")

    def run(self):
        """システム全体を起動"""
        self.logger.info("🚀 お風呂システムを起動します")
        self.logger.info("=" * 50)

        try:
            # JSONファイルの状態をチェック
            self.check_json_files()

            # Djangoサーバーを起動
            self.start_django_server()

            # Djangoサーバーの起動を待つ
            if not self.wait_for_django_ready():
                self.logger.error("❌ Djangoサーバーの起動に失敗しました")
                self.stop_all()
                return

            # お風呂シミュレーターを起動
            self.start_bath_simulator()

            self.logger.info("\n🎉 すべてのプロセスが起動しました！")
            self.logger.info("=" * 50)
            self.logger.info("📱 Web UI: http://127.0.0.1:8000/")
            self.logger.info("🛁 お風呂シミュレーター: 独立プロセス実行中")
            self.logger.info("⏹️  終了するには Ctrl+C を押してください")
            self.logger.info("=" * 50)

            # プロセスの監視ループ
            while self.running:
                # プロセスが生きているかチェック
                for name, process in list(self.processes.items()):
                    if process.poll() is not None:
                        self.logger.error(f"❌ {name}プロセスが予期せず終了しました")
                        self.running = False
                        self._shutdown_event.set()
                        break

                # shutdown_eventを使って応答性を向上
                if self._shutdown_event.wait(timeout=1.0):
                    break

            # 通常終了の場合のクリーンアップ
            if not self.running:
                self.stop_all()

        except KeyboardInterrupt:
            self.logger.info("\n📢 終了要求を受信しました")
            self.running = False
        except Exception as e:
            self.logger.error(f"❌ システム実行中にエラーが発生しました: {e}")
            self.running = False
        finally:
            # 確実にプロセスを停止
            self.stop_all()


def main():
    """メイン関数"""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
    )
    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("🛁 お風呂状態遷移システム（並列プロセス版）")
    logger.info("=" * 60)

    runner = BathSystemRunner()
    runner.run()


if __name__ == "__main__":
    main()
