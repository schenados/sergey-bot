import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from openai import AsyncOpenAI

# На Koyeb токены будут в переменных окружения
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# Локально можно загружать из .env (если переменные не заданы)
if not TELEGRAM_TOKEN or not GROQ_API_KEY:
    try:
        from dotenv import load_dotenv
        load_dotenv()
        TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
        GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    except:
        pass

# Проверка: токены подгрузились?
if not TELEGRAM_TOKEN or not GROQ_API_KEY:
    raise RuntimeError(
        "❌ Токены не найдены! Проверь переменные окружения или файл .env"
    )

# Инициализация бота и Groq клиента
bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()

client = AsyncOpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)

chat_history = {}

SYSTEM_PROMPT = (
    "Ты — Сергей, дружелюбный AI-помощник на базе LLaMA. "
    "Отвечай кратко, по делу, с лёгким юмором."
)


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    chat_id = message.chat.id
    chat_history[chat_id] = [{"role": "system", "content": SYSTEM_PROMPT}]
    await message.answer(
        "👋 Привет! Я Сергей — твой AI-помощник на базе LLaMA (Groq).\n\n"
        "Команды:\n"
        "/reset — очистить историю\n"
        "/info — о модели"
    )


@dp.message(Command("reset"))
async def cmd_reset(message: types.Message):
    chat_history[message.chat.id] = [{"role": "system", "content": SYSTEM_PROMPT}]
    await message.answer("🧹 История очищена.")


@dp.message(Command("info"))
async def cmd_info(message: types.Message):
    await message.answer(
        "🤖 Модель: <b>llama-3.3-70b-versatile</b>\n"
        "🧠 Провайдер: Groq (бесплатно!)\n"
        "⚡ Очень быстро и бесплатно!",
        parse_mode="HTML"
    )


@dp.message()
async def handle_message(message: types.Message):
    chat_id = message.chat.id
    user_text = message.text
    if not user_text:
        return

    if chat_id not in chat_history:
        chat_history[chat_id] = [{"role": "system", "content": SYSTEM_PROMPT}]

    chat_history[chat_id].append({"role": "user", "content": user_text})
    await bot.send_chat_action(chat_id, "typing")

    try:
        response = await client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=chat_history[chat_id],
            temperature=0.7,
            max_tokens=2048
        )
        ai_reply = response.choices[0].message.content
        chat_history[chat_id].append({"role": "assistant", "content": ai_reply})

        if len(chat_history[chat_id]) > 21:
            chat_history[chat_id] = (
                [chat_history[chat_id][0]] + chat_history[chat_id][-20:]
            )

        if len(ai_reply) > 4096:
            for i in range(0, len(ai_reply), 4096):
                await message.answer(ai_reply[i:i + 4096])
        else:
            await message.answer(ai_reply)

    except Exception as e:
        await message.answer(f"⚠️ Ошибка: <code>{e}</code>", parse_mode="HTML")
        logging.error(f"Groq API Error: {e}")


async def main():
    logging.basicConfig(level=logging.INFO)
    print("🟢 Бот Сергей запущен на Groq + LLaMA!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())