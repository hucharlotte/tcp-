
import socket
import random
import json

# ==========================================
# 1. Server 基本設定
# ==========================================

HOST = "0.0.0.0"
PORT = 8888

players = []
hands = [[], []]

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)


# ==========================================
# 2. TCP 傳送訊息
# ==========================================

def send_msg(conn, data):

    message = json.dumps(
        data,
        ensure_ascii=False
    ) + "\n"

    conn.sendall(message.encode("utf-8"))


# ==========================================
# 3. TCP 接收訊息
# ==========================================

def receive_msg(conn, buffer):

    while b"\n" not in buffer:

        data = conn.recv(4096)

        if not data:
            raise ConnectionError("玩家已離線")

        buffer += data

    message, buffer = buffer.split(b"\n", 1)

    return json.loads(message.decode("utf-8")), buffer


# ==========================================
# 4. 建立牌組
# ==========================================

def create_deck():

    suits = ["♠", "♥", "♦", "♣"]

    deck = []

    for suit in suits:

        for rank in range(1, 14):

            deck.append(f"{suit}{rank}")

    # 增加一張鬼牌
    deck.append("JK")

    # 洗牌
    random.shuffle(deck)

    return deck


# ==========================================
# 5. 發牌
# ==========================================

def deal_cards(deck):

    for i, card in enumerate(deck):

        hands[i % 2].append(card)


# ==========================================
# 6. 取得牌的數字
# ==========================================

def get_rank(card):

    if card == "JK":

        return "JK"

    return card[1:]


# ==========================================
# 7. 配對功能
# ==========================================

def remove_pairs(hand):

    counts = {}

    for card in hand:

        rank = get_rank(card)

        if rank not in counts:

            counts[rank] = []

        counts[rank].append(card)

    remaining = []

    pairs = []

    for rank, cards in counts.items():

        # 相同數字兩張配對
        for i in range(len(cards) // 2):

            pair = cards[i * 2:i * 2 + 2]

            pairs.append(pair)

        # 剩餘無法配對的牌保留
        if len(cards) % 2 == 1:

            remaining.append(cards[-1])

    return remaining, pairs


# ==========================================
# 8. Server 顯示雙方手牌
# ==========================================

def show_hands(title):

    print("\n")
    print("=" * 60)

    print(title)

    print("=" * 60)

    for i in range(2):

        print(f"\n玩家 {i + 1} 剩餘手牌：")

        print(hands[i])

        print("剩餘牌數：", len(hands[i]))

    print("=" * 60)


# ==========================================
# 9. 傳送玩家目前狀態
# ==========================================

def send_status():

    for i in range(2):

        send_msg(players[i]["conn"], {

            "type": "status",

            "my_cards": hands[i],

            "opponent_count": len(hands[1 - i])

        })


# ==========================================
# 10. 等待兩位玩家連線
# ==========================================

def connect_players():

    print("=" * 60)
    print("              抽鬼牌 TCP Server")
    print("=" * 60)

    server.bind((HOST, PORT))

    server.listen(2)

    print("Server 啟動成功！")
    print("等待兩位玩家連線...\n")

    for i in range(2):

        conn, addr = server.accept()

        players.append({

            "conn": conn,

            "buffer": b""

        })

        print(f"玩家 {i + 1} 已連線：{addr}")

        send_msg(conn, {

            "type": "welcome",

            "player": i + 1

        })

    print("\n兩位玩家已全部連線！")


# ==========================================
# 11. 遊戲初始化
# ==========================================

def game_start(game_number):

    # 清空上一局手牌
    hands[0].clear()
    hands[1].clear()

    print("\n")
    print("=" * 60)

    print(f"              第 {game_number} 局開始")

    print("=" * 60)

    # 洗牌
    deck = create_deck()

    print("洗牌完成！")
    print("總牌數：", len(deck))

    # 發牌
    deal_cards(deck)

    # 顯示原始手牌
    print("\n========== 初始發牌 ==========")

    for i in range(2):

        print(f"\n玩家 {i + 1} 原始手牌：")

        print(hands[i])

        print("原始牌數：", len(hands[i]))

    # 初始配對
    print("\n========== 初始配對 ==========")

    for i in range(2):

        hands[i], pairs = remove_pairs(hands[i])

        print(f"\n玩家 {i + 1} 初始配對：")

        if pairs:

            print(pairs)

        else:

            print("沒有配對")

        print("配對後剩餘手牌：")

        print(hands[i])

        print("剩餘牌數：", len(hands[i]))

    # 顯示雙方手牌
    show_hands("初始配對完成")


# ==========================================
# 12. 遊戲主程式
# ==========================================

def game_loop(first_player):

    # 設定本局先手
    current = first_player

    round_number = 1

    print("\n========== 遊戲開始 ==========")

    print(f"本局由玩家 {current + 1} 先手！")

    try:

        while True:

            # 判斷遊戲是否結束
            if len(hands[0]) == 0 or len(hands[1]) == 0:

                break

            opponent = 1 - current

            print("\n")
            print("=" * 60)

            print(f"第 {round_number} 回合")

            print(f"輪到玩家 {current + 1}")

            print("=" * 60)

            # 傳送目前雙方手牌數量
            send_status()

            # 通知目前玩家抽牌
            send_msg(players[current]["conn"], {

                "type": "turn",

                "cards_count": len(hands[opponent])

            })

            # 通知另一位玩家等待
            send_msg(players[opponent]["conn"], {

                "type": "wait"

            })

            # 接收玩家選擇
            request, players[current]["buffer"] = receive_msg(

                players[current]["conn"],

                players[current]["buffer"]

            )

            if request.get("type") != "draw":

                send_msg(players[current]["conn"], {

                    "type": "error",

                    "message": "無效的指令"

                })

                continue

            # 取得抽牌位置
            try:

                index = int(request["index"])

            except (ValueError, TypeError, KeyError):

                send_msg(players[current]["conn"], {

                    "type": "error",

                    "message": "輸入錯誤，請重新選擇"

                })

                continue

            # 檢查抽牌位置
            if index < 0 or index >= len(hands[opponent]):

                send_msg(players[current]["conn"], {

                    "type": "error",

                    "message": "牌號超出範圍"

                })

                continue

            # ==================================
            # 13. 抽牌
            # ==================================

            card = hands[opponent].pop(index)

            # 如果抽到鬼牌，隨機插入手牌
            if card == "JK":

                insert_index = random.randint(
                    0,
                    len(hands[current])
                )

                hands[current].insert(insert_index, card)

                print(f"\n玩家 {current + 1} 抽到鬼牌 JK！")

                print(f"JK 隨機插入位置：{insert_index}")

            else:

                # 一般牌放在最後面
                hands[current].append(card)

                print(f"\n玩家 {current + 1} 抽到：{card}")

            # 顯示抽牌後手牌
            print(f"\n玩家 {current + 1} 目前手牌：")

            print(hands[current])

            # ==================================
            # 14. 配對
            # ==================================

            hands[current], pairs = remove_pairs(hands[current])

            print(f"\n玩家 {current + 1} 配對結果：")

            if pairs:

                print("成功配對：", pairs)

            else:

                print("沒有配對成功")

            # 傳送抽牌結果
            send_msg(players[current]["conn"], {

                "type": "result",

                "card": card,

                "pairs": pairs

            })

            # 通知另一位玩家
            send_msg(players[opponent]["conn"], {

                "type": "opponent_draw"

            })

            # ==================================
            # 15. 顯示雙方剩餘手牌
            # ==================================

            show_hands(f"第 {round_number} 回合結束")

            # ==================================
            # 16. 判斷遊戲結束
            # ==================================

            if len(hands[0]) == 0 or len(hands[1]) == 0:

                break

            # 交換回合
            current = opponent

            round_number += 1

        # ==================================
        # 17. 判斷勝負
        # ==================================

        if len(hands[0]) == 0:

            winner = 1

        else:

            winner = 2

        print("\n")
        print("=" * 60)

        print("                 遊戲結束")

        print("=" * 60)

        print(f"恭喜玩家 {winner} 獲勝！")

        show_hands("最終手牌")

        # 通知兩位玩家
        for i in range(2):

            send_msg(players[i]["conn"], {

                "type": "game_over",

                "winner": winner,

                "my_cards": hands[i]

            })

    except (ConnectionError, OSError) as e:

        print("\n遊戲中斷：", e)

        raise


# ==========================================
# 18. 詢問是否重新開始
# ==========================================

def ask_restart():

    print("\n")
    print("=" * 60)

    print("             詢問是否重新開始")

    print("=" * 60)

    # 同時詢問兩位玩家
    for i in range(2):

        send_msg(players[i]["conn"], {

            "type": "rematch_prompt"

        })

    answers = []

    # 等待兩位玩家回答
    for i in range(2):

        request, players[i]["buffer"] = receive_msg(

            players[i]["conn"],

            players[i]["buffer"]

        )

        if request.get("type") == "rematch":

            answer = request.get("answer", "N")

            if not isinstance(answer, str):

                answer = "N"

            answer = answer.upper()

        else:

            answer = "N"

        if answer not in ["Y", "N"]:

            answer = "N"

        answers.append(answer)

        print(f"玩家 {i + 1} 選擇：{answer}")

    # 兩位玩家都同意
    if answers[0] == "Y" and answers[1] == "Y":

        print("\n兩位玩家都同意重新開始！")

        for i in range(2):

            send_msg(players[i]["conn"], {

                "type": "restart"

            })

        return True

    # 有玩家拒絕
    else:

        print("\n有玩家不同意重新開始！")

        for i in range(2):

            send_msg(players[i]["conn"], {

                "type": "exit",

                "message": "遊戲結束，感謝遊玩！"

            })

        return False


# ==========================================
# 19. 關閉 Server
# ==========================================

def cleanup():

    print("\n正在關閉 Server...")

    for player in players:

        try:

            player["conn"].close()

        except OSError:

            pass

    server.close()

    print("Server 已關閉")


# ==========================================
# 20. 主程式
# ==========================================

if __name__ == "__main__":

    try:

        # 兩位玩家連線
        connect_players()

        game_number = 1

        while True:

            # 開始新的一局
            game_start(game_number)

            # ==================================
            # 每局輪流先手
            # 第 1 局：玩家 1
            # 第 2 局：玩家 2
            # 第 3 局：玩家 1
            # ==================================

            first_player = (game_number - 1) % 2

            print("\n================================")

            print(f"第 {game_number} 局")

            print(f"玩家 {first_player + 1} 先手")

            print("================================")

            # 執行遊戲
            game_loop(first_player)

            # 詢問是否重新開始
            if not ask_restart():

                break

            # 下一局
            game_number += 1

        print("\n所有遊戲已結束！")

    except KeyboardInterrupt:

        print("\n使用者中斷 Server")

    except (ConnectionError, OSError) as e:

        print("\nServer 發生錯誤：", e)

    finally:

        cleanup()
