# AI Forex Analyst Bot 📈🤖

A Telegram bot that performs comprehensive technical analysis of currency pairs by combining real-time TradingView charts with the power of Google Gemini AI.

## 🚀 Key Features
* **Multi-Timeframe Analysis**: Automatically captures screenshots from three timeframes (15m, 1h, 4h) for a holistic market view.
* **AI-Powered Insights**: Utilizes Gemini 1.5 Flash to identify patterns, support/resistance zones, and calculate Risk/Reward ratios.
* **Cloud Native**: Fully containerized and optimized for 24/7 operation in the cloud.

## 🛠 Tech Stack
* **Language**: Python 3.10+
* **Framework**: Aiogram 3.x (Asynchronous Telegram Bot API)
* **Automation**: Playwright (for reliable headless browser snapshots)
* **AI Engine**: Google Gemini API
* **Infrastructure**: Docker & Render

## 📦 Deployment
The project is configured for seamless deployment on **Render.com** using Docker:
1. Create a new **Web Service** on Render.
2. Connect this GitHub repository.
3. Set the Runtime to **Docker**.
4. Add the following **Environment Variables**:
   * `TELEGRAM_TOKEN`: Your bot token from @BotFather.
   * `GEMINI_API_KEY`: Your API key from Google AI Studio.

## 💻 Local Setup
1. Clone the repository: `git clone https://github.com/your-username/ai-forex-analyst.git`
2. Install dependencies: `pip install -r requirements.txt`
3. Install Playwright browsers: `playwright install chromium`
4. Create a `.env` file with your credentials.
5. Start the bot: `python main.py`

## 🛡 Security Note
Sensitive information (API keys and tokens) is managed via Environment Variables. **Never commit your `.env` file to the repository.**