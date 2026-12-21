from typing import Literal

from pydantic import BaseModel, Field


class MembershipIn(BaseModel):
    phone: str
    plan: Literal["month", "year"]


class PhoneIn(BaseModel):
    phone: str


class DeactivateIn(BaseModel):
    phone: str
    deactivated: bool


class SettingsIn(BaseModel):
    free_swipes_per_day: int = Field(ge=0, le=1000)
    price_month: int = Field(ge=1, le=100000)
    price_year: int = Field(ge=1, le=1000000)
