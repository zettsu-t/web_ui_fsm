#!/usr/bin/env python3
"""
お風呂状態シミュレーター - 独立プロセス

このスクリプトはお風呂の状態遷移をシミュレートし、
Djangoアプリと独立して動作します。
JSONファイルを使ってDjangoアプリと状態を共有します。
"""

import time
import random
from bath_message_handler import bath_handler


class BathSimulator:
    STATE_TRANSITIONS = {
        "Empty": ["Empty"],
        "PrepareToFill": ["Filling"],
        "Filling": ["Heating"],
        "Heating": ["Ready"],
        "Ready": ["Ready"],
        "PrepareToDrain": ["Draining"],
        "Draining": ["Empty"],
    }

    def __init__(self):
        self.running = True
        print("お風呂シミュレーター開始（JSONメッセージパッシング版）")

    def get_next_state(self, current_state):
        possible_states = self.STATE_TRANSITIONS.get(current_state, [])
        if possible_states:
            return possible_states[0]
        return current_state

    def get_wait_time(self):
        return random.randint(3, 10)

    def check_and_process_commands(self):
        """Djangoからのコマンドをチェックして処理"""
        command_data = bath_handler.get_command()
        if command_data:
            command = command_data["command"]
            current_state = bath_handler.get_current_state()["state"]

            if command == "start_filling" and current_state == "Empty":
                print("コマンド受信: 給湯開始")
                bath_handler.update_state("PrepareToFill")
                print("状態を 給湯開始待ち に変更しました")
                bath_handler.mark_command_processed()
                return True
            elif command == "start_draining" and current_state == "Ready":
                print("コマンド受信: 排水開始")
                bath_handler.update_state("PrepareToDrain")
                print("状態を 排水開始待ち に変更しました")
                bath_handler.mark_command_processed()
                return True
            else:
                # 無効なコマンドは処理済みにマーク
                bath_handler.mark_command_processed()

        return False

    def run(self):
        try:
            while self.running:
                # Djangoからのコマンドをチェック
                command_processed = self.check_and_process_commands()

                # コマンドが処理されたらしばらく待機
                if command_processed:
                    time.sleep(1)
                    continue

                # 自動状態遷移の処理
                current_data = bath_handler.get_current_state()
                current_state = current_data["state"]
                next_state = self.get_next_state(current_state)

                if next_state != current_state:
                    wait_time = self.get_wait_time()
                    current_display = bath_handler.get_state_display(current_state)
                    next_display = bath_handler.get_state_display(next_state)

                    print(f"現在の状態: {current_display}")
                    print(f"{wait_time}秒後に {next_display} に遷移します...")

                    time.sleep(wait_time)

                    bath_handler.update_state(next_state)
                    print(f"状態を {next_display} に変更しました")
                else:
                    time.sleep(1)

        except KeyboardInterrupt:
            print("\nシミュレーター終了")
            self.running = False
        except Exception as e:
            print(f"エラーが発生しました: {e}")
            self.running = False


def main():
    simulator = BathSimulator()
    simulator.run()


if __name__ == "__main__":
    main()
