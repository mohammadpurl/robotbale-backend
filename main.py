import os
import logging
from dotenv import load_dotenv
from bale import Bot, Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery


load_dotenv()
logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("BALE_TOKEN")
bot = Bot(token=TOKEN)

# ==================== دیتابیس ساده (در حافظه) ====================
carts = {}
user_states = {}

# ==================== منوی رستوران ====================
MENU = {
    "food": [
        {"name": "کباب کوبیده", "price": 95000, "id": "k1"},
        {"name": "جوجه کباب", "price": 85000, "id": "j1"},
        {"name": "زرشک پلو با مرغ", "price": 105000, "id": "z1"},
        {"name": "قورمه سبزی", "price": 90000, "id": "q1"},
    ],
    "drink": [
        {"name": "دوغ", "price": 15000, "id": "d1"},
        {"name": "نوشابه", "price": 12000, "id": "d2"},
        {"name": "آب معدنی", "price": 8000, "id": "d3"},
    ],
}


def get_main_menu():
    markup = InlineKeyboardMarkup()

    markup.add(InlineKeyboardButton("🍽 غذاها", callback_data="show_food"))
    markup.add(InlineKeyboardButton("🥤 نوشیدنی‌ها", callback_data="show_drink"))
    markup.add(InlineKeyboardButton("🛒 سبد خرید", callback_data="show_cart"))
    markup.add(InlineKeyboardButton("📅 رزرو میز", callback_data="reserve"))

    return markup


def get_category_keyboard(category: str):
    keyboard = InlineKeyboardMarkup()
    for item in MENU.get(category, []):
        keyboard.add(
            InlineKeyboardButton(
                f"{item['name']} — {item['price']:,} تومان",
                callback_data=f"add_{category}_{item['id']}",
            )
        )
    keyboard.add(InlineKeyboardButton("🔙 بازگشت به منو", callback_data="main_menu"))
    return keyboard


# ==================== هندلر پیام ====================
@bot.event
async def on_message(message: Message):
    user_id = message.author.user_id

    if message.text in ["/start", "/menu"]:
        await message.reply(
            "👋 سلام! به رستوران **X** خوش آمدید.\n\nاز منوی زیر انتخاب کنید:",
            components=get_main_menu(),
        )
    elif user_states.get(user_id) == "waiting_address":
        await message.reply(
            f"✅ آدرس ثبت شد:\n{message.text}\n\nسفارش شما در حال بررسی است."
        )
        user_states[user_id] = None
    else:
        await message.reply("برای شروع /start یا /menu را بزنید.")


# @bot.event
# async def on_callback(callback: CallbackQuery):  # ← این خیلی مهمه!
#     await callback.answer()  # حتماً این خط رو بزن (وگرنه دکمه لودینگ می‌مونه)

#     data = callback.data

#     if data == "home":
#         await callback.message.reply("به خانه خوش آمدی!")
#     elif data == "profile":
#         await callback.message.reply("پروفایل شما")
#     elif data == "games":
#         await callback.message.reply("بخش بازی‌ها")
#     elif data == "settings":
#         await callback.message.reply("تنظیمات")


# ==================== هندلر دکمه‌ها ====================
@bot.event
async def on_callback(callback: CallbackQuery):
    data = callback.data
    user_id = callback.from_user.user_id
    message = callback.message
    if not data or not message:
        return

    if data == "main_menu":
        await message.edit("منوی اصلی:", components=get_main_menu())

    elif data == "show_food":
        await message.edit("🍽 منوی غذاها:", components=get_category_keyboard("food"))

    elif data == "show_drink":
        await message.edit("🥤 نوشیدنی‌ها:", components=get_category_keyboard("drink"))

    elif data.startswith("add_"):
        _, cat, item_id = data.split("_")
        item = next((i for i in MENU.get(cat, []) if i["id"] == item_id), None)
        if item:
            if user_id not in carts:
                carts[user_id] = []
            carts[user_id].append(item)
            await message.reply(f"✅ {item['name']} به سبد خرید اضافه شد.")
            return

    elif data == "show_cart":
        cart = carts.get(user_id, [])
        if not cart:
            await message.reply("🛒 سبد خرید خالی است.")
            return

        text = "🛒 **سبد خرید:**\n\n"
        total = 0
        for item in cart:
            text += f"• {item['name']} — {item['price']:,} تومان\n"
            total += item["price"]
        text += f"\n**مجموع:** {total:,} تومان"

        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton("✅ نهایی کردن سفارش", callback_data="checkout"))
        kb.add(InlineKeyboardButton("🗑 خالی کردن سبد", callback_data="clear_cart"))
        kb.add(InlineKeyboardButton("🔙 بازگشت", callback_data="main_menu"))

        await message.edit(text, components=kb)

    elif data == "clear_cart":
        carts[user_id] = []
        await message.edit("سبد خرید خالی شد.", components=get_main_menu())

    elif data in ["checkout", "takeaway"]:
        await message.reply("📍 لطفاً آدرس تحویل را ارسال کنید:")
        user_states[user_id] = "waiting_address"

    elif data == "reserve":
        await message.reply("📅 سیستم رزرو میز به زودی فعال می‌شود.")


# ==================== قبل از شروع ====================
@bot.event
async def on_before_ready():
    try:
        await bot.delete_webhook()
        print("✅ webhook قبلی پاک شد")
    except:
        pass


# ==================== اجرا ====================
if __name__ == "__main__":
    print("🤖 ربات رستوران در حال شروع...")
    bot.run()  # ← مهم: فقط این خط
