
import asyncio
import os
import aiosqlite

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

DB = "task_premium.db"

menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🎧 Поддержка"),
         KeyboardButton(text="📋 Задания")],
        [KeyboardButton(text="👤 Профиль"),
         KeyboardButton(text="📊 Статистика")],
        [KeyboardButton(text="💸 Вывод средств")]
    ],
    resize_keyboard=True
)

class Withdraw(StatesGroup):
    amount = State()

class Support(StatesGroup):
    message = State()

async def init_db():
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            balance REAL DEFAULT 0,
            completed INTEGER DEFAULT 0
        )
        """)
        await db.execute("""
        CREATE TABLE IF NOT EXISTS withdrawals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount REAL,
            status TEXT DEFAULT 'pending'
        )
        """)
        await db.commit()

async def get_user(user_id):
    async with aiosqlite.connect(DB) as db:
        async with db.execute(
            "SELECT * FROM users WHERE user_id=?", (user_id,)
        ) as cursor:
            return await cursor.fetchone()

@dp.message(CommandStart())
async def start(message: Message):
    async with aiosqlite.connect(DB) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, username) VALUES (?, ?)",
            (message.from_user.id, message.from_user.username or "")
        )
        await db.commit()

    await message.answer(
        "💎 <b>TASK PREMIUM</b>\n\n"
        "Добро пожаловать!\n"
        "Выбирай нужный раздел в меню.",
        reply_markup=menu,
        parse_mode="HTML"
    )

@dp.message(F.text == "📋 Задания")
async def tasks(message: Message):
    await message.answer(
        "📋 <b>КАТАЛОГ ЗАДАНИЙ</b>\n\n"
        "🟣 Ozon Банк\n"
        "🔴 Альфа-Банк\n\n"
        "Задания доступны для создания графических макетов.\n"
        "Подробности уточняй у менеджера.",
        parse_mode="HTML"
    )

@dp.message(F.text == "👤 Профиль")
async def profile(message: Message):
    user = await get_user(message.from_user.id)

    await message.answer(
        f"👤 <b>ТВОЙ ПРОФИЛЬ</b>\n\n"
        f"ID: <code>{message.from_user.id}</code>\n"
        f"Имя: {message.from_user.first_name}\n"
        f"Баланс: {user[2]:.2f} ₽\n"
        f"Выполнено заданий: {user[3]}",
        parse_mode="HTML"
    )

@dp.message(F.text == "📊 Статистика")
async def statistics(message: Message):
    user = await get_user(message.from_user.id)

    await message.answer(
        "📊 <b>ТВОЯ СТАТИСТИКА</b>\n\n"
        f"Выполнено заданий: {user[3]}\n"
        f"Текущий баланс: {user[2]:.2f} ₽",
        parse_mode="HTML"
    )

@dp.message(F.text == "💸 Вывод средств")
async def withdraw_start(message: Message, state: FSMContext):
    user = await get_user(message.from_user.id)

    await message.answer(
        f"💸 <b>ЗАЯВКА НА ВЫВОД</b>\n\n"
        f"Твой баланс: {user[2]:.2f} ₽\n"
        "Минимальная сумма: 100 ₽\n\n"
        "Введи сумму вывода:"
    )
    await state.set_state(Withdraw.amount)

@dp.message(Withdraw.amount)
async def withdraw_finish(message: Message, state: FSMContext):
    try:
        amount = float(message.text.replace(",", "."))
    except (ValueError, AttributeError):
        await message.answer("Введи корректную сумму.")
        return

    if amount < 100:
        await message.answer("Минимальная сумма — 100 ₽.")
        return

    user = await get_user(message.from_user.id)

    if amount > user[2]:
        await message.answer("Недостаточно средств на балансе.")
        return

    async with aiosqlite.connect(DB) as db:
        await db.execute(
            "INSERT INTO withdrawals (user_id, amount) VALUES (?, ?)",
            (message.from_user.id, amount)
        )
        await db.commit()

    if ADMIN_ID:
        await bot.send_message(
            ADMIN_ID,
            "💸 <b>НОВАЯ ЗАЯВКА</b>\n\n"
            f"Пользователь: {message.from_user.id}\n"
            f"Сумма: {amount:.2f} ₽\n"
            "Статус: Ожидает проверки",
            parse_mode="HTML"
        )

    await message.answer("✅ Заявка отправлена менеджеру!")
    await state.clear()

@dp.message(F.text == "🎧 Поддержка")
async def support(message: Message):
    await message.answer(
        "🎧 Поддержка TASK PREMIUM\n\n"
        "По вопросам работы бота обращайся к менеджеру."
    )

async def main():
    await init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
