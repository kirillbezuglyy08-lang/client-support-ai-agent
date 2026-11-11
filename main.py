
import os
import asyncio
import json

from database import init_db, save_inquiry, get_recent_inquiries
from pathlib import Path
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart, Command
from aiogram.types import Message
from aiogram.exceptions import TelegramAPIError

# Загружаем настройки из файла .env
load_dotenv()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

# Получаем токен из переменной окружения
TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError(
        "Не найден BOT_TOKEN. Проверь файл .env"
    )

# Создаём бота и обработчик сообщений
bot = Bot(token=TOKEN)
dp = Dispatcher()
# Загружаем базу знаний компании
BASE_DIR = Path(__file__).resolve().parent
KB_PATH = BASE_DIR / "knowledge_base.json"

with open(KB_PATH, "r", encoding="utf-8") as file:
    KNOWLEDGE_BASE = json.load(file)


# Обрабатываем команду /start
@dp.message(CommandStart())
async def start_handler(message: Message):
    await message.answer(
        "Привет! Я ИИ-агент для обработки "
        "обращений клиентов. Сейчас я нахожусь "
        "в разработке."
    )

#Команда для определения своего ID
@dp.message(Command("myid"))
async def myid_handler(message: Message):
    if message.chat.type != "private" or message.from_user is None:
        return

    await message.answer(
        f"Твой Telegram ID: {message.from_user.id}"
    )
#Проверяем, является ли пользователь администратором
@dp.message(Command("admin"))
async def admin_handler(message: Message):
    if message.chat.type != "private":
        await message.answer(
            "Команда доступна только в личном чате с ботом."
        )
        return

    if message.from_user is None:
        return

    if message.from_user.id != ADMIN_ID:
        await message.answer("Нет доступа.")
        return

    inquiries = get_recent_inquiries()

    if not inquiries:
        await message.answer("Сохранённых обращений пока нет.")
        return

    await message.answer("Последние обращения:")

    for inquiry_id, text, category, created_at in inquiries:
        answer = (
            f"Обращение №{inquiry_id}\n"
            f"Дата: {created_at}\n"
            f"Категория: {category}\n"
            f"Текст: {text[:2500]}"
        )

        await message.answer(answer, parse_mode=None)

# Обрабатываем обычные текстовые сообщения
@dp.message()
async def message_handler(message: Message):
    if not message.text:
        return

    user_text = message.text
    text = user_text.lower()
    services = KNOWLEDGE_BASE["services"]

    # Сначала проверяем, спрашивает ли клиент
    # о конкретной услуге
    for service in services:
        name = service["name"].lower()

        if name in text:
            save_inquiry(
                message.from_user.id,
                message.text,
                "Вопрос об услуге и цене"
            )

            await message.answer(
                f"{service['name']} — {service['price']} руб."
            )
            return

    # Вопросы о ценах
    if any(word in text for word in [
        "цена", "стоимость", "сколько стоит", "прайс"
    ]):
        answer = "Наши услуги и цены:\n"

        for service in services:
            answer += (
                f"• {service['name']} — "
                f"{service['price']} руб.\n"
            )
        save_inquiry(
    message.from_user.id,
    user_text,
    "Вопрос о цене"
)
        await message.answer(answer)
        return

    # Вопросы о графике
    if any(word in text for word in [
        "график", "работаете", "расписание",
        "когда открыты", "время работы"
    ]):
        save_inquiry(
    message.from_user.id,
    user_text,
    "Вопрос о графике работы"
)
        await message.answer(
            f"Наш график: {KNOWLEDGE_BASE['schedule']}"
        )
        return

    # Вопросы об адресе
    if any(word in text for word in [
        "адрес", "где находитесь", "где вы"
    ]):
        save_inquiry(
            message.from_user.id,
            user_text,
            "Вопрос об адресе"
        )
        await message.answer(
            f"Наш адрес: {KNOWLEDGE_BASE['address']}"
        )
        return

    # Частые вопросы из базы знаний
    for item in KNOWLEDGE_BASE["faq"]:
        keywords = item["question"].lower().replace("?", "").split()

        if any(word in text for word in keywords if len(word) > 4):
            save_inquiry(
                message.from_user.id,
                user_text,
                "Часто задаваемый вопрос"
            )
            await message.answer(item["answer"])
            return

    # Если ответа нет, сохраняем вопрос и уведомляем администратора
    save_inquiry(
        message.from_user.id,
        user_text,
        "Требуется ответ сотрудника"
    )

    notification = (
        "Новое обращение требует ответа\n\n"
        f"ID клиента: {message.from_user.id}\n"
        f"Имя: {message.from_user.full_name[:200]}\n\n"
        f"Вопрос: {user_text[:3000]}"
    )

    try:
        await bot.send_message(
            chat_id=ADMIN_ID,
            text=notification,
            parse_mode=None
        )
    except TelegramAPIError as error:
        print(
            "Не удалось уведомить администратора:",
            type(error).__name__
        )

        await message.answer(
            "Я не нашёл ответ в базе знаний. "
            "Ваш вопрос сохранён, но уведомить сотрудника "
            "сейчас не удалось. Попробуйте обратиться позже."
        )
    else:
        await message.answer(
            "Я не нашёл ответ в базе знаний. "
            "Ваш вопрос отправлен сотруднику."
        )




# Запускаем бота
async def main():
    init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
