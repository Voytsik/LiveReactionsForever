"""Реакції на пости. Майбутня черга постів викликатиме scheduler.schedule()."""
import asyncio
import logging
import random
from collections import OrderedDict

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError, TelegramNetworkError, TelegramRetryAfter
from aiogram.types import Message, ReactionTypeEmoji

logger = logging.getLogger(__name__)

# Лише справжні пости: службові повідомлення (закріплення тощо) пропускаємо
POST_TYPES = {"text", "photo", "video", "animation", "document", "audio",
              "voice", "video_note", "sticker", "poll"}


class ReactionScheduler:
    def __init__(self, bot: Bot, reactions: list[str], min_delay: int, max_delay: int):
        self.bot = bot
        self.reactions = reactions
        self.min_delay = min_delay
        self.max_delay = max_delay
        self._tasks: set[asyncio.Task] = set()
        # (chat_id, media_group_id) -> ID першого повідомлення альбому
        self._albums: OrderedDict[tuple[int, str], int] = OrderedDict()

    def schedule(self, chat_id: int, message_id: int, media_group_id: str | None = None) -> None:
        """Планує одну реакцію на пост і одразу повертає керування."""
        key = (chat_id, media_group_id) if media_group_id else None
        if key:
            if key in self._albums:
                self._albums[key] = min(self._albums[key], message_id)
                return  # решту альбому ігноруємо
            self._albums[key] = message_id
            if len(self._albums) > 500:
                self._albums.popitem(last=False)

        task = asyncio.create_task(self._react_later(chat_id, message_id, key))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _react_later(self, chat_id, message_id, key) -> None:
        delay = random.randint(self.min_delay, self.max_delay)
        logger.info("Пост %s: реакція через %s с", message_id, delay)
        await asyncio.sleep(delay)
        if key:
            message_id = self._albums.get(key, message_id)
        await self._set_reaction(chat_id, message_id)

    async def _set_reaction(self, chat_id: int, message_id: int) -> None:
        emoji = random.choice(self.reactions)
        for attempt in range(1, 4):
            try:
                await self.bot.set_message_reaction(
                    chat_id=chat_id, message_id=message_id,
                    reaction=[ReactionTypeEmoji(emoji=emoji)])
                logger.info("Пост %s: поставлено %s", message_id, emoji)
                return
            except TelegramRetryAfter as e:
                await asyncio.sleep(e.retry_after)
            except TelegramNetworkError as e:
                logger.warning("Мережа, спроба %s: %s", attempt, e)
                await asyncio.sleep(5 * attempt)
            except TelegramAPIError as e:
                logger.error("Пост %s: Telegram відмовив: %s", message_id, e)
                return
        logger.error("Пост %s: не вдалося поставити реакцію", message_id)


def create_router(scheduler: ReactionScheduler, channels: set[str]) -> Router:
    router = Router()

    @router.channel_post(F.content_type.in_(POST_TYPES))
    async def on_post(post: Message) -> None:
        username = (post.chat.username or "").lower()
        if username in channels or str(post.chat.id) in channels:
            scheduler.schedule(post.chat.id, post.message_id, post.media_group_id)

    return router
