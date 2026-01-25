import os
import asyncio
from datetime import datetime
from dotenv import load_dotenv

# Привычные инструменты aiogram
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import FSInputFile, InputMediaPhoto

# Инструменты для работы с браузером и ИИ
from playwright.async_api import async_playwright
from google import genai
import PIL.Image

# Файл с настройками валют
import config

# 1. Загружаем секреты
load_dotenv()

# 2. Получаем ключи (имена должны совпадать с файлом .env)
BOT_TOKEN = os.getenv("TELEGRAM_TOKEN")
API_KEY = os.getenv("GEMINI_API_KEY")

# 3. Инициализируем клиента и бота
client = genai.Client(api_key=API_KEY)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

async def get_multiple_screenshots(symbol):
    """Делает 3 скриншота для разных таймфреймов"""
    paths = []
    async with async_playwright() as p:
        # headless=True обязателен для работы на сервере
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={'width': 1280, 'height': 720})

        for interval in config.INTERVALS:
            page = await context.new_page()
            url = f"https://www.tradingview.com/chart/?symbol=FX:{symbol}&interval={interval}"
            print(f"📸 Скриншот {symbol} ТФ:{interval}...")
            try:
                # Увеличиваем таймаут для медленных серверов
                await page.goto(url, wait_until="networkidle", timeout=90000)
                await asyncio.sleep(10) # Даем графикам прогрузиться
                path = f"{symbol}_{interval}.png"
                await page.screenshot(path=path)
                paths.append(path)
                await page.close()
            except Exception as e:
                print(f"Ошибка на ТФ {interval}: {e}")

        await browser.close()
    return paths

async def analyze_triple_charts(image_paths, symbol):
    """Отправляет 3 изображения в Gemini для комплексного анализа"""
    images = [PIL.Image.open(p) for p in image_paths]

    now = datetime.now()
    prompt = (
        f"Ты — эксперт-трейдер. Перед тобой 3 графика {symbol}: 15 мин, 1 час и 4 часа.\n"
        f"Сегодня {now.strftime('%Y-%m-%d %A')}.\n\n"
        "ПРОВЕДИ КОМПЛЕКСНЫЙ АНАЛИЗ:\n"
        "1. СТРУКТУРА: Сравни тренды на разных ТФ (мультитаймфреймовый анализ).\n"
        "2. ПЛАН: Точка входа, SL, TP и расчет Risk/Reward.\n"
        "3. РИСКИ: Учитывай день недели (выходные/пятница) и время сделки.\n"
        "4. ВЕРДИКТ: Резюме по сделке на сегодня.\n\n"
        "Отвечай на русском языке. Используй жирный текст для ключевых зон."
    )

    try:
        # Передаем список всех изображений
        response = client.models.generate_content(
            model="gemini-3-flash-preview",
            contents=[prompt, *images]
        )
        return response.text
    except Exception as e:
        return f"Ошибка ИИ: {e}"


# --- КЛАВИАТУРЫ ---

def get_main_menu():
    builder = InlineKeyboardBuilder()
    for sym in config.SYMBOLS:
        builder.button(text=f"📈 {sym}", callback_data=f"analyze_{sym}")
    builder.button(text="🛑 Остановить бота", callback_data="stop_bot")
    builder.adjust(2)
    return builder.as_markup()


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "Выберите валютную пару для комплексного анализа (15м, 1ч, 4ч):",
        reply_markup=get_main_menu()
    )


@dp.callback_query(F.data.startswith("analyze_"))
async def handle_analysis(callback: types.CallbackQuery):
    symbol = callback.data.split("_")[1]
    await callback.message.edit_text(f"⏳ Собираю данные по **{symbol}** с трех таймфреймов...", parse_mode="Markdown")

    paths = await get_multiple_screenshots(symbol)

    if len(paths) > 0:
        analysis_text = await analyze_triple_charts(paths, symbol)

        # 1. Отправляем альбом из 3 фото
        media = [InputMediaPhoto(media=FSInputFile(p)) for p in paths]
        await bot.send_media_group(chat_id=callback.message.chat.id, media=media)

        # 2. Отправляем текст анализа (с защитой от ошибок форматирования)
        try:
            await bot.send_message(
                chat_id=callback.message.chat.id,
                text=f"✅ **Комплексный отчет {symbol}:**\n\n{analysis_text[:3900]}",
                parse_mode="Markdown"
            )
        except:
            await bot.send_message(
                chat_id=callback.message.chat.id,
                text=f"✅ Результат {symbol}:\n\n{analysis_text[:3900]}"
            )

        # Удаляем файлы
        for p in paths: os.remove(p)

        await bot.send_message(chat_id=callback.message.chat.id, text="Какую пару посмотрим следующей?",
                               reply_markup=get_main_menu())
    else:
        await callback.message.answer("❌ Не удалось получить графики.")


@dp.callback_query(F.data == "stop_bot")
async def handle_stop(callback: types.CallbackQuery):
    await callback.message.edit_text("Бот остановлен. Чтобы запустить снова, нажми /start")


# --- ЗАПУСК ---
async def main():
    print("🚀 Бот с мульти-анализом запущен!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())