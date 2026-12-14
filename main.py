import asyncio
import logging
import os
from datetime import datetime

import pytz
import requests
from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")
CHAT_ID = int(os.getenv("CHAT_ID"))
CITY = "Novorossiysk"
TIMEZONE = "Europe/Moscow"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def get_weather():
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {
        "q": CITY,
        "appid": WEATHER_API_KEY,
        "units": "metric",
        "lang": "ru",
    }
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        d = r.json()
        return (
            round(d["main"]["temp"]),
            round(d["main"]["feels_like"]),
            d["weather"][0]["description"].capitalize(),
            d["wind"]["speed"],
        )
    except Exception as e:
        logging.error(f"Ошибка получения погоды: {e}")
        return None


def funny_comment(temp: int) -> str:
    if temp <= 0:
        return "🥶 ОДЕНЬ КУРТОЧКУ! И ШАПКУ! И ВСЁ ОСТАЛЬНОЕ!"
    if temp <= 5:
        return "🧥 СЕГОДНЯ БУДЕТ ПРОХЛАДНО. КУРТОЧКА — ТВОЙ ЛУЧШИЙ ДРУГ!"
    if temp <= 12:
        return "🌬️ ВЕТРЕНО И СВЕЖО. НЕ ЗАБУДЬ ЧТО-НИБУДЬ НАКИНУТЬ!"
    if temp <= 18:
        return "🌤️ ПРИЯТНАЯ ПРОХЛАДА. МОЖНО И БЕЗ КУРТОЧКИ, НО Я БЫ ВЗЯЛ!"
    if temp <= 25:
        return "☀️ ТЕПЛО! НАСЛАЖДАЙСЯ, ПОКА МОЖЕШЬ!"
    return "🔥 ЖАРА! ОДЕНЬ ЧТО-ТО ЛЁГКОЕ И НЕ ЗАБУДЬ ВОДУ!"


async def send_weather():
    weather = get_weather()
    if weather is None:
        await bot.send_message(CHAT_ID, "⚠️ Не удалось получить погоду. Попробую завтра!")
        return

    temp, feels_like, description, wind_speed = weather
    comment = funny_comment(temp)
    date_str = datetime.now(pytz.timezone(TIMEZONE)).strftime("%d.%m.%Y")

    text = (
        f"🌍 Погода в Новороссийске на {date_str}\n\n"
        f"🌡️ Температура: {temp}°C (ощущается как {feels_like}°C)\n"
        f"📋 {description}\n"
        f"💨 Ветер: {wind_speed} м/с\n\n"
        f"@Background323, {comment}"
    )
    await bot.send_message(CHAT_ID, text)


@dp.message(Command("start"))
async def cmd_start(message):
    await message.answer(
        "Привет! Я буду присылать погоду в Новороссийске каждый день в 8 утра."
    )


@dp.message(Command("weather"))
async def cmd_weather(message):
    weather = get_weather()
    if weather is None:
        await message.answer("Не удалось получить погоду 😔")
        return
    temp, feels_like, description, wind_speed = weather
    await message.answer(
        f"🌡️ {temp}°C (ощущается {feels_like}°C), {description}, ветер {wind_speed} м/с.\n"
        f"{funny_comment(temp)}"
    )


async def main():
    scheduler = AsyncIOScheduler(timezone=TIMEZONE)
    scheduler.add_job(send_weather, "cron", hour=8, minute=0, id="daily_weather")
    scheduler.start()

    logging.info("Бот запущен. Планировщик активен (08:00 МСК).")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())