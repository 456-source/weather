import requests
import statistics
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot, Dispatcher
import asyncio
import config

BOT_TOKEN = config.TELEGRAM_BOT_TOKEN
CHANNELS = config.CHANNELS

LAT = 56.6344
LON = 47.8998

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
scheduler = AsyncIOScheduler()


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

    today = datetime.now().date() + timedelta(days=day_offset)

    target_hours = [9, 12, 15, 18, 21]

    text = ""
    all_temps = []
    all_winds = []
    all_desc = []

    if day_offset == 0:
        text += "Сегодня в Йошкар-Оле погода следующая:\n\n"
    else:
        text += "🌦Завтра в Йошкар-Оле погода будет следующая:\n\n"

    for i, time_str in enumerate(times):
        dt = datetime.fromisoformat(time_str)
        if dt.date() == today and dt.hour in target_hours:
            temp = temps[i]
            wind = winds[i]
            code = codes[i]
            desc = WEATHER_CODES.get(code, "неизвестно")

            all_temps.append(temp)
            all_winds.append(wind)
            all_desc.append(desc)

            text += f"🕛{dt.hour}.00: {temp}°C, ветер:{wind} м/с, {desc}\n"

    if all_temps:
        avg_temp = round(statistics.mean(all_temps), 1)
        avg_wind = round(statistics.mean(all_winds), 1)
        common_desc = max(set(all_desc), key=all_desc.count)

        text += (
            f"\n🌦Общее состояние: {common_desc}\n\n"
            f"🌡Средняя температура: {avg_temp}°C\n\n"
            f"💨Средняя скорость ветра: {avg_wind} м/с\n\n"
            f"✅ Данные берутся с Open-Meteo"
        )

    return text


async def send_today_weather():
    text = format_weather(day_offset=0)
    for channel in CHANNELS:
        await bot.send_message(chat_id=channel, text=text)


async def send_tomorrow_weather():
    text = format_weather(day_offset=1)
    for channel in CHANNELS:
        await bot.send_message(chat_id=channel, text=text)


async def main():
    scheduler.add_job(send_today_weather, "cron", hour=8, minute=00)
    scheduler.add_job(send_tomorrow_weather, "cron", hour=21, minute=00)
    scheduler.start()

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
