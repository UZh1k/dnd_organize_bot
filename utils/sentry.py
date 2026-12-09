import os

import sentry_sdk
from sentry_sdk.integrations.aiohttp import AioHttpIntegration
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.integrations.stdlib import StdlibIntegration

from consts import BOT_TOKEN, ENVIRONMENT


def _scrub_error(event, _hint):
    for exception in event.get("exception", {}).get("values", []):
        module = exception.get("module") or ""
        message = exception.get("value")
        if module.startswith(("sqlalchemy.", "asyncpg.", "psycopg2.", "telebot.")):
            # Exception text can include query parameters or Telegram responses.
            exception["value"] = "[Filtered]"
        elif message and BOT_TOKEN:
            exception["value"] = message.replace(BOT_TOKEN, "[Filtered]")
    return event


def configure_sentry() -> None:
    dsn = os.getenv("SENTRY_DSN")
    if not dsn:
        return

    environment = ENVIRONMENT or "development"
    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        release=os.getenv("SENTRY_RELEASE") or os.getenv("KAMAL_VERSION"),
        traces_sample_rate=0.1 if environment == "production" else 1.0,
        # Telegram API URLs contain the bot token. Send only explicit app logs.
        disabled_integrations=[AioHttpIntegration, StdlibIntegration, LoggingIntegration],
        data_collection={
            "user_info": False,
            "http_bodies": [],
            "http_headers": {"request": {"mode": "off"}},
            "cookies": {"mode": "off"},
            "url_query_params": {"mode": "off"},
            "stack_frame_variables": False,
            "database_query_data": False,
        },
        before_send=_scrub_error,
    )
