# bot.py

import telebot
import sqlite3
from telebot.types import *

TOKEN = "8602263101:AAHm59vd_fDJc4VLDCgu5qHNow5rg0q7aUc"
ADMIN_ID = 8265696901

bot = telebot.TeleBot(TOKEN)

# ================= قاعدة البيانات =================

conn = sqlite3.connect(
    "hosting.db",
    check_same_thread=False
)

conn.row_factory = sqlite3.Row

c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS users(
    user_id INTEGER PRIMARY KEY,
    balance REAL DEFAULT 0
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS orders(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    plan TEXT,
    price REAL,
    status TEXT
)
""")

conn.commit()

# ================= أدوات =================

def create_user(user_id):

    c.execute(
        "SELECT * FROM users WHERE user_id=?",
        (user_id,)
    )

    if not c.fetchone():

        c.execute(
            "INSERT INTO users(user_id,balance) VALUES(?,?)",
            (user_id,0)
        )

        conn.commit()

def get_balance(user_id):

    c.execute(
        "SELECT balance FROM users WHERE user_id=?",
        (user_id,)
    )

    user = c.fetchone()

    return user["balance"]

def add_balance(user_id, amount):

    c.execute(
        "UPDATE users SET balance = balance + ? WHERE user_id=?",
        (amount,user_id)
    )

    conn.commit()

# ================= القائمة =================

def main_menu(user_id):

    markup = InlineKeyboardMarkup(row_width=1)

    markup.add(
        InlineKeyboardButton(
            "🖥️ شراء استضافة",
            callback_data="hosting"
        )
    )

    markup.add(
        InlineKeyboardButton(
            "💰 رصيدي",
            callback_data="balance"
        )
    )

    if user_id == ADMIN_ID:

        markup.add(
            InlineKeyboardButton(
                "⚙️ لوحة الأدمن",
                callback_data="admin"
            )
        )

    return markup

# ================= start =================

@bot.message_handler(commands=['start'])
def start(message):

    user_id = message.from_user.id

    create_user(user_id)

    bot.send_message(
        user_id,
        """
🚀 أهلاً بك في بوت الاستضافة

يمكنك شراء استضافة بسهولة من خلال البوت.
""",
        reply_markup=main_menu(user_id)
    )

# ================= الأزرار =================

@bot.callback_query_handler(func=lambda call: True)
def callback(call):

    user_id = call.from_user.id
    data = call.data

    # ===== الرصيد =====

    if data == "balance":

        balance = get_balance(user_id)

        bot.answer_callback_query(
            call.id,
            f"💰 رصيدك: {balance} ج",
            show_alert=True
        )

    # ===== شراء استضافة =====

    elif data == "hosting":

        markup = InlineKeyboardMarkup(row_width=1)

        markup.add(
            InlineKeyboardButton(
                "🔥 استضافة أسبوع - 50ج",
                callback_data="buy_week"
            )
        )

        markup.add(
            InlineKeyboardButton(
                "⚡ استضافة شهر - 150ج",
                callback_data="buy_month"
            )
        )

        markup.add(
            InlineKeyboardButton(
                "💎 استضافة VIP - 300ج",
                callback_data="buy_vip"
            )
        )

        markup.add(
            InlineKeyboardButton(
                "⬅️ رجوع",
                callback_data="back"
            )
        )

        bot.edit_message_text(
            "🖥️ اختر خطة الاستضافة:",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup
        )

    # ===== شراء =====

    elif data in ["buy_week", "buy_month", "buy_vip"]:

        plans = {
            "buy_week": ("استضافة أسبوع", 50),
            "buy_month": ("استضافة شهر", 150),
            "buy_vip": ("استضافة VIP", 300)
        }

        plan_name, price = plans[data]

        balance = get_balance(user_id)

        if balance < price:

            bot.answer_callback_query(
                call.id,
                "❌ رصيدك غير كافي",
                show_alert=True
            )

            return

        c.execute(
            "UPDATE users SET balance = balance - ? WHERE user_id=?",
            (price,user_id)
        )

        c.execute(
            "INSERT INTO orders(user_id,plan,price,status) VALUES(?,?,?,?)",
            (
                user_id,
                plan_name,
                price,
                "done"
            )
        )

        conn.commit()

        proof = f"""
✅ تم شراء الاستضافة بنجاح

━━━━━━━━━━
🖥️ الخطة: {plan_name}
💰 السعر: {price} ج
👤 العميل: {user_id}
━━━━━━━━━━
🚀 سيتم تجهيز الاستضافة قريباً
"""

        bot.send_message(
            user_id,
            proof
        )

    # ===== رجوع =====

    elif data == "back":

        bot.edit_message_text(
            "🏠 القائمة الرئيسية",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=main_menu(user_id)
        )

    # ===== لوحة الأدمن =====

    elif data == "admin":

        if user_id != ADMIN_ID:
            return

        markup = InlineKeyboardMarkup(row_width=1)

        markup.add(
            InlineKeyboardButton(
                "💰 شحن رصيد",
                callback_data="add_balance"
            )
        )

        markup.add(
            InlineKeyboardButton(
                "📦 الطلبات",
                callback_data="orders"
            )
        )

        markup.add(
            InlineKeyboardButton(
                "⬅️ رجوع",
                callback_data="back"
            )
        )

        bot.edit_message_text(
            "⚙️ لوحة الأدمن",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup
        )

    # ===== شحن الرصيد =====

    elif data == "add_balance":

        msg = bot.send_message(
            user_id,
            """
💰 ابعت بالشكل ده:

الايدي المبلغ

مثال:
123456789 100
"""
        )

        bot.register_next_step_handler(
            msg,
            admin_balance
        )

    # ===== الطلبات =====

    elif data == "orders":

        c.execute(
            "SELECT * FROM orders ORDER BY id DESC LIMIT 10"
        )

        orders = c.fetchall()

        text = "📦 آخر الطلبات\n\n"

        for o in orders:

            text += f"""
🆔 {o['user_id']}
📦 {o['plan']}
💰 {o['price']} ج
━━━━━━━━━━
"""

        bot.send_message(
            user_id,
            text
        )

# ================= شحن الرصيد =================

def admin_balance(message):

    if message.from_user.id != ADMIN_ID:
        return

    try:

        user_id, amount = message.text.split()

        add_balance(
            int(user_id),
            float(amount)
        )

        bot.send_message(
            message.chat.id,
            "✅ تم شحن الرصيد بنجاح"
        )

    except:

        bot.send_message(
            message.chat.id,
            "❌ الصيغة خطأ"
        )

print("Hosting Bot Running...")
bot.infinity_polling()