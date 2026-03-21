from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Tariff:
    code: str
    title: str
    days: int
    stars_price: int


TRIAL_DAYS = 1
TRIAL_TRAFFIC_GB = 5

TARIFFS: tuple[Tariff, ...] = (
    Tariff(code='plan_7', title='7 дней', days=7, stars_price=90),
    Tariff(code='plan_30', title='30 дней', days=30, stars_price=299),
    Tariff(code='plan_90', title='90 дней', days=90, stars_price=799),
)

TARIFF_MAP = {tariff.code: tariff for tariff in TARIFFS}
