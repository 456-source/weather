import os
import requests
import statistics
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot, Dispatcher
import asyncio

# Получаем переменные из Railway
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHANNELS = os.getenv("CHANNELS")

if not BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN не найден в переменных окружения")

if not CHANNELS:
    raise ValueError("CHANNELS не найден в переменных окружения")

CHANNELS = CHANNELS.split(",")

LAT = 56.6344
LON = 47.8998

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
scheduler = AsyncIOScheduler(timezone="Europe/Moscow")


WEATHER_CODES = {
    0: "ясно",
    1: "преимущественно ясно",
    2: "переменная облачность",
    3: "пасмурно",
    45: "туман",
    48: "изморозь",
    51: "небольшой дождь",
    53: "дождь",
    55: "сильный дождь",
    61: "дождь",
    63: "сильный дождь",
    65: "ливень",
    71: "снег",
    73: "сильный снег",
    75: "метель",
    80: "ливень",
    95: "гроза"
}


def get_weather_data():
    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={LAT}&longitude={LON}"
        f"&hourly=temperature_2m,windspeed_10m,weathercode"
        f"&timezone=Europe/Moscow"
    )
    response = requests.get(url)
    return response.json()


def format_weather(day_offset=0):
    data = get_weather_data()

    times = data["hourly"]["time"]
    temps = data["hourly"]["temperature_2m"]
    winds = data["hourly"]["windspeed_10m"]
    codes = data["hourly"]["weathercode"]

    target_date = datetime.now().date() + timedelta(days=day_offset)
    target_hours = [9, 12, 15, 18, 21]

    text = ""
    all_temps = []
    all_winds = []
    all_desc = []

    if day_offset == 0:
        text += "Сегодня в Йошкар-Оле погода следующая:\n"
    else:
        text += "Завтра в Йошкар-Оле погода будет следующая:\n"

    for i, time_str in enumerate(times):
        dt = datetime.fromisoformat(time_str)
        if dt.date() == target_date and dt.hour in target_hours:
            temp = temps[i]
            wind = winds[i]
            code = codes[i]
            desc = WEATHER_CODES.get(code, "неизвестно")

            all_temps.append(temp)
            all_winds.append(wind)
            all_desc.append(desc)

            text += f"{dt.hour}.00 - {temp}°C, ветер {wind} м/с, {desc}\n"

    if all_temps:
        avg_temp = round(statistics.mean(all_temps), 1)
        avg_wind = round(statistics.mean(all_winds), 1)
        common_desc = max(set(all_desc), key=all_desc.count)

        text += (
            f"\nОбщее состояние: {common_desc}\n"
            f"Средняя температура: {avg_temp}°C\n"
            f"Средняя скорость ветра: {avg_wind} м/с"
        )

    return text


async def send_today_weather():
    text = format_weather(day_offset=0)
    for channel in CHANNELS:
        await bot.send_message(chat_id=channel.strip(), text=text)


async def send_tomorrow_weather():
    text = format_weather(day_offset=1)
    for channel in CHANNELS:
        await bot.send_message(chat_id=channel.strip(), text=text)


async def main():
    scheduler.add_job(send_today_weather, "cron", hour=7, minute=0)
    scheduler.add_job(send_tomorrow_weather, "cron", hour=21, minute=0)
    scheduler.start()

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
