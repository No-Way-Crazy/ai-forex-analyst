import os
import asyncio
from datetime import datetime
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import FSInputFile, InputMediaPhoto

from playwright.async_api import async_playwright
from google import genai
import PIL.Image

import config

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_TOKEN")
API_KEY = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=API_KEY)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


async def get_multiple_screenshots(symbol):
    paths = []
    async with async_playwright() as p:
        # headless=True — чтобы окно не мешало тебе работать
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={'width': 1280, 'height': 720})

        for interval in config.INTERVALS:
            page = await context.new_page()
            url = f"https://www.tradingview.com/chart/?symbol=FX:{symbol}&interval={interval}"
            print(f"📸 Обработка {symbol} ТФ:{interval}...")
            try:
                await page.goto(url, wait_until="networkidle", timeout=60000)
                await asyncio.sleep(7)

                # --- БЛОК ОТДАЛЕНИЯ (SCROLL ZOOM) ---
                await page.mouse.move(640, 360)  # Наводим в центр
                for _ in range(15):
                    await page.mouse.wheel(0, 500)
                    await asyncio.sleep(0.5)
                # ------------------------------------

                path = f"{symbol}_{interval}.png"
                await page.screenshot(path=path)
                paths.append(path)
                await page.close()
            except Exception as e:
                print(f"Ошибка на ТФ {interval}: {e}")

        await browser.close()
    return paths


async def analyze_charts(image_paths, symbol):
    images = [PIL.Image.open(p) for p in image_paths]
    now = datetime.now()

    prompt = (
        f"Ты — эксперт-трейдер. Перед тобой 4 графика {symbol}: "
        f"15 минут, 1 час, 4 часа и 1 ДЕНЬ.\n"
        f"Сегодня: {now.strftime('%Y-%m-%d %A')}.\n\n"
        "ПРОВЕДИ КОМПЛЕКСНЫЙ АНАЛИЗ:\n"
        "1. СТРУКТУРА: Сравни тренды на разных ТФ (мультитаймфреймовый анализ).\n"
        "2. ЗОНЫ: Найди ближайшие сильные уровни на 1D и 4H.\n"
        "3. РИСКИ: Учитывай день недели (выходные/пятница) и время сделки.\n"
        "4. ВЕРДИКТ: Дай точку входа (на 15м/1ч), SL и TP с учетом дневного запаса хода, расчет Risk/Reward.\n\n"
        "5. ПРОГНОЗ: Опиши свои ожидания и виденье подальшей ситуации на рынке\n"
        "Отвечай на русском языке. Ключевые параметры выделяй жирным."
    )

    try:
        # Используем актуальную модель
        response = client.models.generate_content(
            model="gemini-3.0-flash-preview",
            contents=[prompt, *images]
        )
        return response.text
    except Exception as e:
        return f"Ошибка ИИ: {e}"


def get_main_menu():
    builder = InlineKeyboardBuilder()
    for sym in config.SYMBOLS:
        builder.button(text=f"📈 {sym}", callback_data=f"analyze_{sym}")
    builder.button(text="🛑 Остановить", callback_data="stop_bot")
    builder.adjust(2)
    return builder.as_markup()


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer("Выбери пару для анализа (15м, 1ч, 4ч, 1д):",
    reply_markup=get_main_menu())


@dp.callback_query(F.data.startswith("analyze_"))
async def handle_analysis(callback: types.CallbackQuery):
    symbol = callback.data.split("_")[1]
    await callback.message.edit_text(f"⏳ Анализ **{symbol}** (4 таймфрейма)...", parse_mode="Markdown")

    paths = await get_multiple_screenshots(symbol)

    if len(paths) > 0:
        analysis_text = await analyze_charts(paths, symbol)

        # Отправляем фото
        media = [InputMediaPhoto(media=FSInputFile(p)) for p in paths]
        await bot.send_media_group(chat_id=callback.message.chat.id, media=media)

        # Безопасная отправка текста
        final_text = analysis_text if analysis_text else "Ошибка получения текста."
        try:
            await bot.send_message(
                chat_id=callback.message.chat.id,
                text=f"✅ **Комплексный отчет {symbol}:**\n\n{final_text[:3900]}",
                parse_mode="Markdown"
            )
        except:
            await bot.send_message(
                chat_id=callback.message.chat.id,
                text=f"✅ Результат {symbol}:\n\n{final_text[:3900]}"
            )

        for p in paths: os.remove(p)
        await bot.send_message(chat_id=callback.message.chat.id, text="Какую пару посмотрим следующей?", reply_markup=get_main_menu())
    else:
        await callback.message.answer("❌ Не удалось получить графики.")


@dp.callback_query(F.data == "stop_bot")
async def handle_stop(callback: types.CallbackQuery):
    await callback.message.edit_text("Бот остановлен. Чтобы запустить снова, нажми /start")


async def main():
    print("🚀 Бот с мульти-анализом запущен!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("Остановка...")