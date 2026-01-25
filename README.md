# AI Forex Analyst Bot

Analysis of major currency pair charts with TradingView using AI. The program operates via a bot in Telegram.

## Features
* **Multi-Timeframe Analysis**: Analyzes 1h, 4h, and 1d charts for a comprehensive market view.
* **AI Powered**: Uses Google Gemini Pro Vision to interpret technical indicators and price action.
* **Telegram Integration**: Get professional trading reports directly to your phone.

## Technologies
* Python 3.10+
* Aiogram 3.x (Telegram Bot API)
* Google Generative AI
* Selenium (for automated chart snapshots)

## Setup
1. Clone the repository.
2. Install dependencies: `pip install -r requirements.txt`.
3. Create a `.env` file with your `TELEGRAM_TOKEN`, `TELEGRAM_CHAT_ID`, and `GEMINI_API_KEY`.
4. Run `python main.py`.

## Deployment
This project is configured for **Render.com**. 
It includes a custom build script (`render-build.sh`) to install Google Chrome in the cloud environment.