import html
import os
import sqlite3
from datetime import datetime
import telebot
from telebot import types

BOT_TOKEN = os.getenv("BOT_TOKEN", "9039949251:AAFF3dNwliK1KdMFYsG510BZp3m8qSITSB4")
ADMIN_ID = int(os.getenv("ADMIN_ID", "8868230578"))
GROUP_CHAT = os.getenv("GROUP_CHAT", "@SN_OFFICIAL_GUILD_TOUR")
GROUP_LINK = os.getenv("GROUP_LINK", "https://t.me/SN_OFFICIAL_GUILD_TOUR")
TOURNAMENT_DATE = os.getenv("TOURNAMENT_DATE", "৫ জানুয়ারি, ২০২৭")
TOURNAMENT_TIME = os.getenv("TOURNAMENT_TIME", "বিকাল ৬টা ৩০ মিনিট")
MAX_SLOTS = int(os.getenv("MAX_SLOTS", "25"))
DB_PATH = os.getenv("DB_PATH", "tourney_clean.db")

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

conn = sqlite3.connect(DB_PATH, check_same_thread=False)
cur = conn.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS regs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slot_no INTEGER UNIQUE,
    user_id INTEGER,
    username TEXT,
    player_name TEXT UNIQUE,
    guild_uid TEXT,
    created_at TEXT
)
""")
conn.commit()

draft = {}

def esc(val):
    return html.escape(str(val))

def menu_kb():
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton("⚔️ ফ্রি গিল্ড টুর্নামেন্ট — Register", callback_data="reg_start"),
        types.InlineKeyboardButton("🔒 পেইড টুর্নামেন্ট (Stock Out)", callback_data="paid_out"),
    )
    kb.row(
        types.InlineKeyboardButton("🎟️ My Tickets", callback_data="tickets"),
        types.InlineKeyboardButton("📜 Rules (50+)", callback_data="rules"),
    )
    kb.add(types.InlineKeyboardButton("👑 Join SN Official Channel", url=GROUP_LINK))
    return kb

def count_regs():
    cur.execute("SELECT COUNT(*) FROM regs")
    return cur.fetchone()[0]

def free_slot():
    cur.execute("SELECT slot_no FROM regs")
    used = {r[0] for r in cur.fetchall()}
    for s in range(1, MAX_SLOTS + 1):
        if s not in used:
            return s
    return None

def slot_bar(used, total):
    filled = int((used / total) * 10) if total else 0
    return "▰" * filled + "▱" * (10 - filled)

@bot.message_handler(commands=["start"])
def start(msg):
    draft.pop(msg.from_user.id, None)
    used = count_regs()
    left = MAX_SLOTS - used
    text = (
        "👑 <b>SN ROYAL CLASH — GUILD TOURNAMENT</b>\n"
        "<code>══════════════════════════════</code>\n"
        "⚔️ <b>PLAY • COMPETE • WIN</b>\n\n"
        "🥇 <b>1st Prize:</b> <code>৳250</code>\n"
        "🥈 <b>2nd Prize:</b> <code>৳100</code>\n"
        f"📅 <b>Date:</b> {esc(TOURNAMENT_DATE)}\n"
        f"🕒 <b>Time:</b> {esc(TOURNAMENT_TIME)}\n"
        f"🎟️ <b>Slots:</b> <code>{used}/{MAX_SLOTS}</code> (বাকি: <code>{left}</code>)\n"
        f"<code>{slot_bar(used, MAX_SLOTS)}</code>\n"
        "<blockquote>ℹ️ শুধুমাত্র SN Official Guild মেম্বারদের জন্য। একই ইউজার দিয়ে একাধিকবার রেজিস্ট্রেশন করা যাবে, তবে <b>Player Name</b> আলাদা হতে হবে।</blockquote>"
    )
    bot.send_message(msg.chat.id, text, reply_markup=menu_kb())

@bot.message_handler(commands=["clearall"])
def clearall(msg):
    if msg.from_user.id != ADMIN_ID:
        return
    cur.execute("DELETE FROM regs")
    conn.commit()
    draft.clear()
    bot.send_message(msg.chat.id, "🗑️ <b>All registration data cleared.</b>")

@bot.message_handler(commands=["list"])
def list_cmd(msg):
    if msg.from_user.id != ADMIN_ID:
        return
    cur.execute("SELECT slot_no, player_name, guild_uid FROM regs ORDER BY slot_no")
    rows = cur.fetchall()
    if not rows:
        return bot.send_message(msg.chat.id, "📭 এখনো কোনো রেজিস্ট্রেশন নেই।")
    lines = [f"<code>#{s:02d}</code> | <b>{esc(p)}</b> | <code>{esc(u)}</code>" for s, p, u in rows]
    bot.send_message(msg.chat.id, "📋 <b>REGISTERED ROSTER</b>\n" + "\n".join(lines)[:3900])

@bot.callback_query_handler(func=lambda c: True)
def cb(call):
    uid = call.from_user.id
    cid = call.message.chat.id
    d = call.data

    if d == "paid_out":
        bot.answer_callback_query(call.id, "🔒 পেইড টুর্নামেন্ট এখন Stock Out! পরবর্তীতে চালু হবে।", show_alert=True)
        return

    bot.answer_callback_query(call.id)

    if d == "rules":
        text = (
            "📜 <b>TOURNAMENT RULEBOOK</b>\n"
            "<code>══════════════════════════════</code>\n"
            "🔥 <b>Level Requirement:</b> মিনিমাম <code>50+</code> Level ID\n"
            "🛡️ <b>Guild Status:</b> অবশ্যই আমাদের Guild-এ Join থাকতে হবে\n"
            "🚫 <b>Fair Play:</b> Hack, Panel, Script বা Teaming সম্পূর্ণ নিষিদ্ধ\n"
            f"📢 <b>Updates:</b> {esc(GROUP_LINK)}"
        )
        bot.send_message(cid, text, disable_web_page_preview=True)

    elif d == "tickets":
        cur.execute("SELECT slot_no, player_name, guild_uid FROM regs WHERE user_id=? ORDER BY slot_no", (uid,))
        rows = cur.fetchall()
        if not rows:
            bot.send_message(cid, "🎟️ আপনার কোনো টিকিট নেই। উপরের বাটন থেকে রেজিস্ট্রেশন করুন।")
        else:
            lines = [f"• Slot <code>#{s:02d}</code> — <b>{esc(p)}</b> (<code>{esc(u)}</code>)" for s, p, u in rows]
            bot.send_message(cid, "🎟️ <b>YOUR TOURNAMENT PASSES</b>\n<code>══════════════════════════════</code>\n" + "\n".join(lines))

    elif d == "reg_start":
        if free_slot() is None:
            bot.send_message(cid, "🚫 <b>সব ২৫টি স্লট পূর্ণ হয়ে গেছে!</b>")
            return
        draft[uid] = {"step": "name"}
        bot.send_message(
            cid,
            "📝 <b>GUILD REGISTRATION — STEP 1/2</b>\n"
            "<code>──────────────────────────────</code>\n"
            "আপনার <b>Player Name (IGN)</b> লিখুন:"
        )

    elif d == "cancel":
        draft.pop(uid, None)
        bot.send_message(cid, "❌ রেজিস্ট্রেশন বাতিল করা হয়েছে। আবার শুরু করতে /start দিন।")

    elif d == "submit":
        st = draft.get(uid)
        if not st or "name" not in st or "uid" not in st:
            bot.send_message(cid, "⚠️ সেশন শেষ। আবার /start দিয়ে চেষ্টা করুন।")
            return
        slot = free_slot()
        if slot is None:
            bot.send_message(cid, "🚫 স্লট শেষ!")
            return
        uname = f"@{call.from_user.username}" if call.from_user.username else "NoUsername"
        now = datetime.now().strftime("%d %b %I:%M %p")
        try:
            cur.execute(
                "INSERT INTO regs (slot_no, user_id, username, player_name, guild_uid, created_at) VALUES (?,?,?,?,?,?)",
                (slot, uid, uname, st["name"], st["uid"], now),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            draft.pop(uid, None)
            bot.send_message(cid, "⚠️ এই <b>Player Name</b> দিয়ে already রেজিস্ট্রেশন আছে। আলাদা নাম দিন।")
            return

        pname, guid = st["name"], st["uid"]
        draft.pop(uid, None)
        used = count_regs()

        user_card = (
            "🏆 <b>REGISTRATION CONFIRMED</b>\n"
            "<code>══════════════════════════════</code>\n"
            f"🎟️ <b>Slot:</b> <code>#{slot:02d}/{MAX_SLOTS}</code>\n"
            f"⚔️ <b>Player:</b> <b>{esc(pname)}</b>\n"
            f"🆔 <b>Guild UID:</b> <code>{esc(guid)}</code>\n"
            f"📅 <b>Date:</b> {esc(TOURNAMENT_DATE)}\n"
            f"🕒 <b>Time:</b> {esc(TOURNAMENT_TIME)}\n"
            "<blockquote>🔥 নির্ধারিত সময়ে অনলাইনে থাকবেন। দেখা হবে যুদ্ধের ময়দানে!</blockquote>"
        )
        bot.send_message(cid, user_card, reply_markup=menu_kb())

        channel_card = (
            "👑 <b>NEW CONTENDER LOCKED IN</b>\n"
            "<code>══════════════════════════════</code>\n"
            f"⚔️ <b>Player:</b> <b>{esc(pname)}</b>\n"
            f"🆔 <b>Guild UID:</b> <code>{esc(guid)}</code>\n"
            f"🎟️ <b>Slot:</b> <code>#{slot:02d}/{MAX_SLOTS}</code>  <code>{slot_bar(used, MAX_SLOTS)}</code>\n"
            f"📅 <b>Match:</b> {esc(TOURNAMENT_DATE)} • {esc(TOURNAMENT_TIME)}\n"
            "🥇 <code>৳250</code>  |  🥈 <code>৳100</code>\n"
            "🔥 <i>PLAY • COMPETE • WIN</i>"
        )

        admin_card = (
            "⚡ <b>ADMIN ALERT — NEW REGISTRATION</b>\n"
            "<code>──────────────────────────────</code>\n"
            f"• <b>Slot:</b> <code>#{slot:02d}/{MAX_SLOTS}</code>\n"
            f"• <b>Player:</b> <b>{esc(pname)}</b>\n"
            f"• <b>Guild UID:</b> <code>{esc(guid)}</code>\n"
            f"• <b>Telegram:</b> {esc(uname)} (<code>{uid}</code>)\n"
            f"• <b>Time:</b> {esc(now)}"
        )

        for target, payload in ((ADMIN_ID, admin_card), (GROUP_CHAT, channel_card)):
            try:
                bot.send_message(target, payload)
            except Exception as e:
                print(f"Notify failed ({target}): {e}")

@bot.message_handler(content_types=["text"])
def text_handler(msg):
    if msg.text.startswith("/"):
        return
    uid = msg.from_user.id
    st = draft.get(uid)
    if not st:
        return
    txt = msg.text.strip()
    if st["step"] == "name":
        st["name"] = txt
        st["step"] = "uid"
        bot.send_message(
            msg.chat.id,
            "📝 <b>GUILD REGISTRATION — STEP 2/2</b>\n"
            "<code>──────────────────────────────</code>\n"
            "আপনার <b>Guild UID</b> লিখুন:"
        )
    elif st["step"] == "uid":
        st["uid"] = txt
        kb = types.InlineKeyboardMarkup()
        kb.add(
            types.InlineKeyboardButton("✅ Confirm & Submit", callback_data="submit"),
            types.InlineKeyboardButton("❌ Cancel", callback_data="cancel"),
        )
        preview = (
            "📋 <b>CONFIRM YOUR ENTRY</b>\n"
            "<code>──────────────────────────────</code>\n"
            f"⚔️ <b>Player:</b> <b>{esc(st['name'])}</b>\n"
            f"🆔 <b>Guild UID:</b> <code>{esc(st['uid'])}</code>"
        )
        bot.send_message(msg.chat.id, preview, reply_markup=kb)

print("✅ Bot running...")
bot.infinity_polling(skip_pending=True)