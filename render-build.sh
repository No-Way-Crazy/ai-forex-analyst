#!/usr/bin/env bash
# exit on error
set -o errexit

# Установка обычных библиотек из requirements
pip install -r requirements.txt

# Установка браузеров Playwright и их системных зависимостей
playwright install chromium
playwright install-deps chromium