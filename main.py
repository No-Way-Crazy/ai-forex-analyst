import os
import asyncio
from datetime import datetime
from dotenv import load_dotenv

# Инструменты aiogram
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import FSInputFile, InputMediaPhoto

# Инструменты для браузера и ИИ
from playwright.async_api import async_playwright
from google import genai
import PIL.Image

# Файл с настройками (убедись, что он есть рядом)
import config

# 1. Загружаем ключи из .env
load_dotenv()
BOT_TOKEN = os.getenv("TELEGRAM_TOKEN")
API_KEY = os.getenv("GEMINI_API_KEY")

# 2. Инициализация
client = genai.Client(api_key=API_KEY)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


async def get_multiple_screenshots(symbol):
    """Делает 3 скриншота с автоматическим отдалением масштаба"""
    paths = []
    async with async_playwright() as p:
        # headless=False позволит тебе увидеть, как открывается браузер (для теста)
        # Для тихой работы смени на True
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(viewport={'width': 1280, 'height': 720})

        for interval in config.INTERVALS:
            page = await context.new_page()
            url = f"https://www.tradingview.com/chart/?symbol=FX:{symbol}&interval={interval}"
            print(f"📸 Обработка {symbol} (ТФ: {interval})...")

            try:
                # Переходим и ждем загрузки
                await page.goto(url, wait_until="networkidle", timeout=60000)
                await asyncio.sleep(5)  # Ждем прогрузки индикаторов

                # --- БЛОК ОТДАЛЕНИЯ (ZOOM OUT) ---
                # Кликаем в область графика, чтобы сфокусироваться
                await page.mouse.click(640, 360)

                # Имитируем нажатие клавиши "Стрелка вниз" 5 раз для отдаления
                # В TradingView это один из способов изменить масштаб
                for _ in range(5):
                    await page.keyboard.press("ArrowDown")
                    await asyncio.sleep(0.3)
                # --------------------------------

                path = f"{symbol}_{interval}.png"
                await page.screenshot(path=path)
                paths.append(path)
                await page.close()
            except Exception as e:
                print(f"❌ Ошибка на {interval}: {e}")

        await browser.close()
    return paths


async def analyze_triple_charts(image_paths, symbol):
    """Анализ трех графиков через Gemini"""
    images = [PIL.Image.open(p) for p in image_paths]
    now = datetime.now()

    prompt = (
        f"Ты — эксперт-трейдер. Проанализируй 3 графика {symbol} (15м, 1ч, 4ч).\n"
        f"Дата: {now.strftime('%Y-%m-%d %A')}.\n\n"
        "ЗАДАЧА:\n"
        "1. Определи глобальный и локальный тренды.\n"
        "2. Найди ключевые уровни поддержки и сопротивления.\n"
        "3. Дай рекомендацию: Вход, Стоп-лосс, Тейк-профит.\n"
        "4. Оцени риск/награду.\n\n"
        "Отвечай кратко и по делу на русском языке. Используй жирный текст для зон."
    )

    try:
        # Используем модель flash для быстрого анализа
        response = client.models.generate_content(
            model="gemini-2.0-flash-exp",
            contents=[prompt, *images]
        )
        return response.text
    except Exception as e:
        return f"Ошибка ИИ: {e}"


# --- ОБРАБОТЧИКИ ТЕЛЕГРАМ ---

def get_main_menu():
    builder = InlineKeyboardBuilder()
    for sym in config.SYMBOLS:
        builder.button(text=f"📈 {sym}", callback_data=f"analyze_{sym}")
    builder.adjust(2)
    return builder.as_markup()


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "Привет! Выбери валютную пару для анализа:",
        reply_markup=get_main_menu()
    )


@dp.callback_query(F.data.startswith("analyze_"))
async def handle_analysis(callback: types.CallbackQuery):
    symbol = callback.data.split("_")[1]

    # Редактируем старое сообщение, чтобы не спамить
    await callback.message.edit_text(f"⏳ Анализирую **{symbol}**... Это займет около 30 секунд.")

    paths = await get_multiple_screenshots(symbol)

    if paths:
        analysis_text = await analyze_triple_charts(paths, symbol)

        # Отправляем фото
        media = [InputMediaPhoto(media=FSInputFile(p)) for p in paths]
        await bot.send_media_group(chat_id=callback.message.chat.id, media=media)

        # Отправляем текст
        await bot.send_message(
            chat_id=callback.message.chat.id,
            text=f"✅ **Отчет по {symbol}:**\n\n{analysis_text}",
            parse_mode="Markdown"
        )

        # Чистим файлы за собой
        for p in paths:
            if os.path.exists(p): os.remove(p)

        await bot.send_message(
            chat_id=callback.message.chat.id,
            text="Готов к следующему анализу!",
            reply_markup=get_main_menu()
        )
    else:
        await callback.message.answer("❌ Ошибка при получении скриншотов.")


# --- ЗАПУСК ---
async def main():
    print("🚀 Локальный бот запущен и готов к работе!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("Бот остановлен")