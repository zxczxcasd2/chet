from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    bot_token: str = Field(alias='BOT_TOKEN')
    bot_username: str = Field(alias='BOT_USERNAME')
    admin_ids_raw: str = Field(alias='ADMIN_IDS', default='')

    support_url: HttpUrl = Field(alias='SUPPORT_URL')
    timezone: str = Field(alias='TIMEZONE', default='Europe/Moscow')

    database_url: str = Field(alias='DATABASE_URL', default='sqlite+aiosqlite:///./lumoconnect.db')

    marzban_base_url: HttpUrl = Field(alias='MARZBAN_BASE_URL')
    marzban_username: str = Field(alias='MARZBAN_USERNAME')
    marzban_password: str = Field(alias='MARZBAN_PASSWORD')
    marzban_inbound_tag: str = Field(alias='MARZBAN_INBOUND_TAG', default='')

    stars_currency: Literal['XTR'] = Field(alias='STARS_CURRENCY', default='XTR')
    stars_provider_token: str = Field(alias='STARS_PROVIDER_TOKEN', default='')

    app_name: str = Field(alias='APP_NAME', default='LumoConnect')
    hiddify_download_url: HttpUrl = Field(alias='HIDDIFY_DOWNLOAD_URL', default='https://hiddify.com/')

    @property
    def admin_ids(self) -> set[int]:
        if not self.admin_ids_raw.strip():
            return set()
        return {int(value.strip()) for value in self.admin_ids_raw.split(',') if value.strip()}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
