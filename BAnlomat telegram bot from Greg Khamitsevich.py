
import requests
import time
from datetime import datetime

TOKEN = "8011665694:AAFVucyC_G98auCLxW-M1sYhNT1IFoGL-_w"
API_URL = f"https://api.telegram.org/bot{TOKEN}/"


PASSWORD = "4301"
user_sessions = {}  # user_id → { authorized, balance, state, history }


def send_message(chat_id, text, reply_markup=None):
    data = {"chat_id": chat_id, "text": text}
    if reply_markup:
        data["reply_markup"] = reply_markup
    requests.post(API_URL + "sendMessage", json=data)

def get_updates(offset=None):
    params = {"timeout": 100, "offset": offset}
    r = requests.get(API_URL + "getUpdates", params=params)
    return r.json()

def main_menu():
    return {
        "keyboard": [
            ["Баланс"],
            ["Снятие"],
            ["Пополнение"],
            ["История операций"],
            ["Выйти"]
        ],
        "resize_keyboard": True
    }


def handle_start(chat_id, user_id):
    user_sessions[user_id] = {
        "authorized": False,
        "balance": 1000,
        "state": "wait_password",
        "history": []
    }
    send_message(chat_id, "Введите пароль:")

def check_password(chat_id, user_id, text):
    if text == PASSWORD:
        user_sessions[user_id]["authorized"] = True
        user_sessions[user_id]["state"] = "menu"
        send_message(chat_id, "Добро пожаловать!", reply_markup=main_menu())
    else:
        send_message(chat_id, "Неверный пароль")

def show_balance(chat_id, user):
    send_message(chat_id, f"Баланс: {user['balance']} руб.")

def withdraw(chat_id, user, text):
    try:
        sum_w = int(text)
        if sum_w <= 0:
            send_message(chat_id, "Сумма должна быть положительной.")
            return

        if sum_w > user["balance"]:
            send_message(chat_id, "Недостаточно средств!")
            return

        user["balance"] -= sum_w
        user["history"].append(
            (datetime.now(), "Снятие", sum_w)
        )
        user["state"] = "menu"
        send_message(chat_id, "Операция выполнена.", reply_markup=main_menu())
    except:
        send_message(chat_id, "Введите корректное число.")

def deposit(chat_id, user, text):
    try:
        sum_d = int(text)
        if sum_d <= 0:
            send_message(chat_id, "Сумма должна быть положительной.")
            return

        user["balance"] += sum_d
        user["history"].append(
            (datetime.now(), "Пополнение", sum_d)
        )
        user["state"] = "menu"
        send_message(chat_id, "Баланс пополнен.", reply_markup=main_menu())

    except:
        send_message(chat_id, "Введите корректное число.")

def show_history(chat_id, user):
    if not user["history"]:
        send_message(chat_id, "История пуста.")
        return

    text = "История операций:\n\n"
    for t, name, value in user["history"]:
        text += f"{t.strftime('%Y-%m-%d %H:%M:%S')} — {name}: {value} руб.\n"

    send_message(chat_id, text)

def logout(chat_id, user_id):
    user_sessions[user_id]["authorized"] = False
    user_sessions[user_id]["state"] = "wait_password"
    send_message(chat_id, "Вы вышли. Введите пароль:")



def run_bot():
    print("Бот запущен.")
    last_update_id = None

    while True:
        updates = get_updates(last_update_id)
        if "result" not in updates:
            continue

        for update in updates["result"]:
            last_update_id = update["update_id"] + 1

            if "message" not in update:
                continue

            msg = update["message"]
            chat_id = msg["chat"]["id"]
            user_id = msg["from"]["id"]
            text = msg.get("text", "")

            # /start
            if text == "/start":
                handle_start(chat_id, user_id)
                continue

            # Если нет сессии — требуем /start
            if user_id not in user_sessions:
                send_message(chat_id, "Нажмите /start")
                continue

            user = user_sessions[user_id]

            # Авторизация
            if user["state"] == "wait_password":
                check_password(chat_id, user_id, text)
                continue


            if user["state"] == "menu":
                if text == "Баланс":
                    show_balance(chat_id, user)
                elif text == "Снятие":
                    user["state"] = "wait_withdraw"
                    send_message(chat_id, "Введите сумму снятия:")
                elif text == "Пополнение":
                    user["state"] = "wait_deposit"
                    send_message(chat_id, "Введите сумму пополнения:")
                elif text == "История операций":
                    show_history(chat_id, user)
                elif text == "Выйти":
                    logout(chat_id, user_id)
                else:
                    send_message(chat_id, "Выберите пункт меню.")
                continue


            if user["state"] == "wait_withdraw":
                withdraw(chat_id, user, text)
                continue


            if user["state"] == "wait_deposit":
                deposit(chat_id, user, text)
                continue

        time.sleep(0.1)


if __name__ == "__main__":
    run_bot()