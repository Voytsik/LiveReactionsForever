"""Налаштування. Усе, крім токена, має значення за замовчуванням."""
import os


def _list(name: str, default: str) -> list[str]:
    return [x.strip() for x in os.getenv(name, default).split(",") if x.strip()]


BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# Канали через кому: @username або числовий ID (-100...)
CHANNELS = {c.lstrip("@").lower() for c in _list("CHANNELS", "@vorefile_group_ua")}

# Telegram приймає емодзі без невидимого символу U+FE0F, тому прибираємо його
REACTIONS = [r.replace("\ufe0f", "") for r in _list("REACTIONS", "❤,🔥,👍,❤‍🔥")]

# Затримка перед реакцією, секунди (2–5 хвилин)
MIN_DELAY = int(os.getenv("MIN_DELAY", "120"))
MAX_DELAY = int(os.getenv("MAX_DELAY", "300"))

PORT = int(os.getenv("PORT", "8080"))
