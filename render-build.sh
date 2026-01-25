#!/usr/bin/env bash
# exit on error
set -o errexit

# 1. Установка обычных библиотек из requirements
pip install -r requirements.txt

# 2. Установка только бинарника браузера (без системных зависимостей)
playwright install chromium