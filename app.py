import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiohttp import web

import config
from reactions import ReactionScheduler, create_router


class SafeFormatter(logging.Formatter):
    """Не дає токену потрапити в логи."""
    def format(self, record):
        text = super().format(record)
        return text.replace(config.BOT_TOKEN, "***") if config.BOT_TOKEN else text


def setup_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(SafeFormatter("%(asctime)s - %(levelname)s - %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=[handler])

    # без "Update id=... is handled"
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)

    # без "Start polling", "Polling stopped" і "Received SIGTERM signal"
    dispatcher = logging.getLogger("aiogram.dispatcher")
    dispatcher.setLevel(logging.WARNING)
    dispatcher.addFilter(lambda r: r.msg != "Received %s signal")


async def start_web() -> web.AppRunner:
    """Сторінка для пінгу, щоб Render не засинав."""
    async def home(_):
        return web.Response(text="Bot is running!")

    app = web.Application()
    app.router.add_get("/", home)
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", config.PORT).start()
    return runner


async def main() -> None:
    setup_logging()
    if not config.BOT_TOKEN:
        raise SystemExit("Не задано змінну середовища BOT_TOKEN")

    bot = Bot(config.BOT_TOKEN)
    scheduler = ReactionScheduler(bot, config.REACTIONS, config.MIN_DELAY, config.MAX_DELAY)
    dp = Dispatcher()
    dp.include_router(create_router(scheduler, config.CHANNELS))

    runner = await start_web()
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
