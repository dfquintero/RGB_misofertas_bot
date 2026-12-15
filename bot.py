from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import aiohttp
import discord
from discord.ext import tasks
from dotenv import load_dotenv

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("misofertas_bot")

EPIC_FREE_GAMES_URL = (
    "https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions"
)
GAMERPOWER_STEAM_URL = (
    "https://www.gamerpower.com/api/giveaways?platform=steam&type=game"
)
POSTED_FILE = Path(__file__).resolve().parent / "posted.json"
CHECK_INTERVAL_HOURS = 6
MAX_DESCRIPTION_LENGTH = 300

NON_PERMANENT_KEYWORDS = (
    "free weekend",
    "free-to-play weekend",
    "play for free until",
    "free trial",
    "closed beta",
    "beta key",
    "in-game loot",
)

EPIC_IMAGE_PREFERENCE = (
    "OfferImageWide",
    "DieselStoreFrontWide",
    "Thumbnail",
    "OfferImageTall",
)


@dataclass
class FreeGame:
    id: str
    title: str
    store: str
    url: str
    description: str
    image_url: str | None = None
    end_date: str | None = None
    worth: str | None = None


def truncate_text(text: str, max_length: int = MAX_DESCRIPTION_LENGTH) -> str:
    cleaned = " ".join((text or "").split())
    if len(cleaned) <= max_length:
        return cleaned
    return cleaned[: max_length - 3].rstrip() + "..."


def load_posted_ids(path: Path | None = None) -> set[str]:
    target = path or POSTED_FILE
    if not target.exists():
        return set()
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            return {str(item) for item in raw}
        logger.warning("%s no contiene una lista JSON válida; se reiniciará en memoria.", target)
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("No se pudo leer %s: %s", target, exc)
    return set()


def save_posted_ids(posted_ids: set[str], path: Path | None = None) -> None:
    target = path or POSTED_FILE
    tmp_path = target.with_suffix(".json.tmp")
    tmp_path.write_text(
        json.dumps(sorted(posted_ids), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    tmp_path.replace(target)


def _parse_iso_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _format_discord_timestamp(dt: datetime) -> str:
    unix_ts = int(dt.timestamp())
    return f"<t:{unix_ts}:f> (<t:{unix_ts}:R>)"


def _build_epic_url(element: dict[str, Any]) -> str:
    for mapping_list in (
        element.get("offerMappings") or [],
        (element.get("catalogNs") or {}).get("mappings") or [],
    ):
        for mapping in mapping_list:
            if mapping.get("pageType") == "productHome" and mapping.get("pageSlug"):
                return f"https://store.epicgames.com/p/{mapping['pageSlug']}"
        for mapping in mapping_list:
            if mapping.get("pageSlug"):
                return f"https://store.epicgames.com/p/{mapping['pageSlug']}"

    product_slug = (element.get("productSlug") or "").strip()
    if product_slug and product_slug != "[]":
        if product_slug.endswith("/home"):
            product_slug = product_slug[: -len("/home")]
        return f"https://store.epicgames.com/p/{product_slug}"

    url_slug = (element.get("urlSlug") or "").strip()
    if url_slug and url_slug != "[]":
        return f"https://store.epicgames.com/p/{url_slug}"

    return "https://store.epicgames.com/free-games"


def _pick_epic_image(element: dict[str, Any]) -> str | None:
    key_images = element.get("keyImages") or []
    by_type = {img.get("type"): img.get("url") for img in key_images if img.get("url")}
    for preferred in EPIC_IMAGE_PREFERENCE:
        if preferred in by_type:
            return by_type[preferred]
    for img in key_images:
        if img.get("url"):
            return img["url"]
    return None


def parse_epic_free_games(
    payload: dict[str, Any], now: datetime | None = None
) -> list[FreeGame]:
    now = now or datetime.now(timezone.utc)
    elements = (
        payload.get("data", {})
        .get("Catalog", {})
        .get("searchStore", {})
        .get("elements", [])
    )

    games: list[FreeGame] = []
    for element in elements:
        promotions = element.get("promotions")
        if not isinstance(promotions, dict):
            continue

        active_offer: dict[str, Any] | None = None
        for group in promotions.get("promotionalOffers") or []:
            for offer in group.get("promotionalOffers") or []:
                discount = (offer.get("discountSetting") or {}).get("discountPercentage")
                if discount != 0:
                    continue
                start_dt = _parse_iso_datetime(offer.get("startDate"))
                end_dt = _parse_iso_datetime(offer.get("endDate"))
                if start_dt and start_dt > now:
                    continue
                if end_dt and end_dt <= now:
                    continue
                active_offer = offer
                break
            if active_offer:
                break

        if not active_offer:
            continue

        raw_id = element.get("id")
        title = element.get("title")
        if not raw_id or not title:
            continue

        end_dt = _parse_iso_datetime(active_offer.get("endDate"))
        end_date_str = _format_discord_timestamp(end_dt) if end_dt else None

        games.append(
            FreeGame(
                id=f"epic:{raw_id}",
                title=title,
                store="Epic Games Store",
                url=_build_epic_url(element),
                description=truncate_text(element.get("description") or ""),
                image_url=_pick_epic_image(element),
                end_date=end_date_str,
            )
        )

    return games


def _is_permanent_steam_game(item: dict[str, Any]) -> bool:
    status = str(item.get("status") or "").strip().lower()
    item_type = str(item.get("type") or "").strip().lower()
    if status != "active" or item_type != "game":
        return False

    combined_text = f"{item.get('title', '')} {item.get('description', '')}".lower()
    if any(keyword in combined_text for keyword in NON_PERMANENT_KEYWORDS):
        return False

    return True


def parse_gamerpower_steam_games(payload: Any) -> list[FreeGame]:
    if not isinstance(payload, list):
        return []

    games: list[FreeGame] = []
    for item in payload:
        if not isinstance(item, dict) or not _is_permanent_steam_game(item):
            continue

        raw_id = item.get("id")
        title = item.get("title")
        url = item.get("open_giveaway_url") or item.get("gamerpower_url")
        if raw_id is None or not title or not url:
            continue

        raw_end_date = str(item.get("end_date") or "").strip()
        end_date_str: str | None = None
        if raw_end_date and raw_end_date.upper() != "N/A":
            try:
                parsed_end = datetime.strptime(raw_end_date, "%Y-%m-%d %H:%M:%S").replace(
                    tzinfo=timezone.utc
                )
                end_date_str = _format_discord_timestamp(parsed_end)
            except ValueError:
                end_date_str = raw_end_date

        worth = str(item.get("worth") or "").strip()
        if not worth or worth.upper() == "N/A":
            worth = None

        games.append(
            FreeGame(
                id=f"steam:{raw_id}",
                title=title,
                store="Steam",
                url=url,
                description=truncate_text(item.get("description") or ""),
                image_url=item.get("image") or item.get("thumbnail"),
                end_date=end_date_str,
                worth=worth,
            )
        )

    return games


async def fetch_epic_free_games(session: aiohttp.ClientSession) -> list[FreeGame]:
    async with session.get(EPIC_FREE_GAMES_URL) as response:
        response.raise_for_status()
        payload = await response.json()
    return parse_epic_free_games(payload)


async def fetch_steam_free_games(session: aiohttp.ClientSession) -> list[FreeGame]:
    async with session.get(GAMERPOWER_STEAM_URL) as response:
        if response.status == 201:
            return []
        response.raise_for_status()
        payload = await response.json()
    return parse_gamerpower_steam_games(payload)


def build_embed(game: FreeGame) -> discord.Embed:
    color = 0x0078F2 if game.store == "Epic Games Store" else 0x1B2838
    embed = discord.Embed(
        title=game.title,
        url=game.url,
        description=game.description or "Juego gratis disponible para reclamar.",
        color=color,
    )
    embed.add_field(name="Tienda", value=game.store, inline=True)
    if game.worth:
        embed.add_field(name="Valor original", value=game.worth, inline=True)
    if game.end_date:
        embed.add_field(name="Disponible hasta", value=game.end_date, inline=False)
    if game.image_url:
        embed.set_image(url=game.image_url)
    embed.set_footer(text="Gratis para quedártelo • RGB MisOfertas")
    return embed


class FreeGamesBot(discord.Client):
    def __init__(self, channel_id: int, run_once: bool = False) -> None:
        super().__init__(intents=discord.Intents.default())
        self.channel_id = channel_id
        self.run_once = run_once
        self.http_session: aiohttp.ClientSession | None = None
        self._once_task: asyncio.Task[None] | None = None

    async def setup_hook(self) -> None:
        self.http_session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=20),
            headers={"User-Agent": "RGB-misofertas-bot/1.0"},
        )
        if self.run_once:
            self._once_task = asyncio.create_task(self._run_once_and_close())
        else:
            self.check_free_games.start()

    async def close(self) -> None:
        if self.check_free_games.is_running():
            self.check_free_games.cancel()
        if (
            self._once_task is not None
            and not self._once_task.done()
            and self._once_task is not asyncio.current_task()
        ):
            self._once_task.cancel()
        if self.http_session and not self.http_session.closed:
            await self.http_session.close()
        await super().close()

    async def _run_once_and_close(self) -> None:
        try:
            await self.wait_until_ready()
            await self.run_check()
        except Exception as exc:
            logger.exception("Error inesperado durante la ejecución única: %s", exc)
        finally:
            await self.close()

    async def on_ready(self) -> None:
        logger.info("Bot conectado como %s (ID: %s)", self.user, self.user.id if self.user else "N/A")

    async def _get_target_channel(self) -> discord.abc.Messageable | None:
        channel = self.get_channel(self.channel_id)
        if channel is None:
            try:
                channel = await self.fetch_channel(self.channel_id)
            except discord.DiscordException as exc:
                logger.error("No se pudo obtener el canal %s: %s", self.channel_id, exc)
                return None
        if not isinstance(channel, discord.abc.Messageable):
            logger.error("El canal %s no admite el envío de mensajes.", self.channel_id)
            return None
        return channel

    async def run_check(self) -> None:
        if self.http_session is None:
            return

        logger.info("Consultando juegos gratis en Epic Games y Steam...")
        games: list[FreeGame] = []

        try:
            epic_games = await fetch_epic_free_games(self.http_session)
            logger.info("Epic Games: %d oferta(s) gratuita(s) activa(s).", len(epic_games))
            games.extend(epic_games)
        except Exception as exc:
            logger.error("Error al consultar la API de Epic Games: %s", exc)

        try:
            steam_games = await fetch_steam_free_games(self.http_session)
            logger.info("Steam (GamerPower): %d giveaway(s) activo(s).", len(steam_games))
            games.extend(steam_games)
        except Exception as exc:
            logger.error("Error al consultar la API de GamerPower (Steam): %s", exc)

        if not games:
            return

        posted_ids = load_posted_ids()
        new_games = [game for game in games if game.id not in posted_ids]
        if not new_games:
            logger.info("No hay juegos gratis nuevos para publicar.")
            return

        channel = await self._get_target_channel()
        if channel is None:
            return

        for game in new_games:
            try:
                await channel.send(embed=build_embed(game))
                posted_ids.add(game.id)
                save_posted_ids(posted_ids)
                logger.info("Publicado: [%s] %s (%s)", game.store, game.title, game.id)
            except discord.DiscordException as exc:
                logger.error("Error al publicar %s (%s): %s", game.title, game.id, exc)

    @tasks.loop(hours=CHECK_INTERVAL_HOURS)
    async def check_free_games(self) -> None:
        await self.run_check()

    @check_free_games.before_loop
    async def before_check_free_games(self) -> None:
        await self.wait_until_ready()

    @check_free_games.error
    async def on_check_free_games_error(self, error: BaseException) -> None:
        logger.exception("Error inesperado en el loop check_free_games: %s", error)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Bot de Discord para publicar juegos gratis de Epic Games y Steam."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Ejecuta una sola revisión y cierra el bot al terminar (ideal para cron / GitHub Actions).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    load_dotenv()

    token = (os.getenv("DISCORD_TOKEN") or "").strip()
    channel_id_raw = (os.getenv("CHANNEL_ID") or "").strip()

    if not token:
        raise SystemExit("Falta la variable DISCORD_TOKEN en el entorno o archivo .env")
    if not channel_id_raw or not channel_id_raw.isdigit():
        raise SystemExit(
            "Falta o es inválida la variable CHANNEL_ID en el entorno o archivo .env (debe ser un ID numérico)"
        )

    bot = FreeGamesBot(channel_id=int(channel_id_raw), run_once=args.once)
    bot.run(token, log_handler=None)


if __name__ == "__main__":
    main()
