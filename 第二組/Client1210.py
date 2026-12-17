import socket
import json

# ==========================================
# 1. TCP 連線設定
# ==========================================

HOST = "192.168.250.15"
PORT = 8888

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

buffer = b""


# ==========================================
# 2. 傳送訊息
# ==========================================

def send_msg(data):

    message = json.dumps(data, ensure_ascii=False) + "\n"

    client.sendall(message.encode("utf-8"))


# ==========================================
# 3. 接收訊息
# ==========================================

def receive_msg():

    global buffer

    while b"\n" not in buffer:

        data = client.recv(4096)

        if not data:

            raise ConnectionError("Server 已斷線")

        buffer += data

    message, buffer = buffer.split(b"\n", 1)

    return json.loads(message.decode("utf-8"))


# ==========================================
# 4. 顯示自己的手牌
# ==========================================

def show_cards(cards):

    print("\n你的手牌：")

    if not cards:

        print("目前沒有手牌")

        return

    for i, card in enumerate(cards):

        print(f"[{i}] {card}", end="   ")

    print("\n")


# ==========================================
# 5. 遊戲主程式
# ==========================================

def main():

    # 連接 Server
    client.connect((HOST, PORT))

    print("成功連線到 Server！")

    # 接收玩家編號
    data = receive_msg()

    player_id = data["player"]

    print("\n")
    print("=" * 45)
    print("             抽鬼牌遊戲")
    print("=" * 45)

    print(f"你是玩家 {player_id}")

    print("等待另一位玩家連線...\n")

    # ======================================
    # 遊戲循環
    # ======================================

    while True:

        data = receive_msg()

        msg_type = data["type"]

        # ==================================
        # 顯示目前手牌
        # ==================================

        if msg_type == "status":

            cards = data["my_cards"]

            print("\n")
            print("-" * 45)

            print("目前你的手牌：")

            show_cards(cards)

            print(
                "對方剩餘牌數：",
                data["opponent_count"]
            )

            print("-" * 45)

        # ==================================
        # 輪到自己抽牌
        # ==================================

        elif msg_type == "turn":

            print("\n")
            print("=" * 45)

            print("輪到你抽牌！")

            print(
                "對方目前有",
                data["cards_count"],
                "張牌"
            )

            print("=" * 45)

            while True:

                try:

                    index = int(
                        input("請輸入要抽取的牌的位置：")
                    )

                    if 0 <= index < data["cards_count"]:

                        break

                    print("位置錯誤，請重新輸入！")

                except ValueError:

                    print("請輸入數字！")

            # 傳送抽牌指令
            send_msg({

                "type": "draw",

                "index": index

            })

        # ==================================
        # 等待對方抽牌
        # ==================================

        elif msg_type == "wait":

            print("\n等待對方抽牌中...")

        # ==================================
        # 抽牌結果
        # ==================================

        elif msg_type == "result":

            print("\n")
            print("=" * 45)

            print("你抽到了：", data["card"])

            if data["pairs"]:

                print("\n成功配對並移除：")

                for pair in data["pairs"]:

                    print(pair)

            else:

                print("\n沒有配對成功！")

            print("=" * 45)

        # ==================================
        # 對方已經抽牌
        # ==================================

        elif msg_type == "opponent_draw":

            print("\n對方已經抽牌！")

        # ==================================
        # 錯誤訊息
        # ==================================

        elif msg_type == "error":

            print("\n錯誤：", data["message"])

        # ==================================
        # 遊戲結束
        # ==================================

        elif msg_type == "game_over":

            print("\n")
            print("=" * 45)

            print("             遊戲結束")

            print("=" * 45)

            if data["winner"] == player_id:

                print("\n恭喜你！你獲勝了！")

            else:

                print("\n很可惜！你輸了！")

            print("\n你的最終手牌：")

            print(data["my_cards"])

            print("\n等待重新開始的選擇...")

        # ==================================
        # 詢問是否重新開始
        # ==================================

        elif msg_type == "rematch_prompt":

            print("\n")
            print("=" * 45)

            print("          是否重新開始？")

            print("=" * 45)

            while True:

                answer = input(
                    "是否再玩一局？(Y/N)："
                ).strip().upper()

                if answer in ["Y", "N"]:

                    break

                print("輸入錯誤，請輸入 Y 或 N！")

            # 傳送重新開始選擇
            send_msg({

                "type": "rematch",

                "answer": answer

            })

            if answer == "Y":

                print("\n已送出重新開始申請！")

                print("等待另一位玩家確認...")

            else:

                print("\n你選擇結束遊戲！")

        # ==================================
        # 重新開始新的一局
        # ==================================

        elif msg_type == "restart":

            print("\n")
            print("=" * 45)

            print("       重新開始新的一局！")

            print("=" * 45)

            print("Server 正在重新洗牌...")
            print("請稍候！")

        # ==================================
        # 結束遊戲
        # ==================================

        elif msg_type == "exit":

            print("\n")
            print("=" * 45)

            print(data["message"])

            print("=" * 45)

            break

        # ==================================
        # Server 通知斷線
        # ==================================

        elif msg_type == "disconnected":

            print("\n遊戲中斷！")

            print(data["message"])

            break


# ==========================================
# 6. 執行程式
# ==========================================

if __name__ == "__main__":

    try:

        main()

    except ConnectionRefusedError:

        print("無法連線！請確認 Server 是否啟動。")

    except (ConnectionError, OSError) as e:

        print("連線錯誤：", e)

    except KeyboardInterrupt:

        print("\n玩家離開遊戲！")

    finally:

        client.close()

        print("Client 已關閉")