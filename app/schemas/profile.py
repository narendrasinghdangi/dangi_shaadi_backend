from typing import Literal

from pydantic import BaseModel, Field


class ProfileIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    gender: Literal["male", "female"]
    dob: str
    height_cm: int | None = Field(None, ge=120, le=230)
    marital_status: str | None = Field(None, max_length=30)
    education: str | None = Field(None, max_length=80)
    occupation: str | None = Field(None, max_length=80)
    income: str | None = Field(None, max_length=40)
    gotra: str | None = Field(None, max_length=60)
    mother_tongue: str | None = Field(None, max_length=40)
    diet: str | None = Field(None, max_length=20)
    village: str | None = Field(None, max_length=80)
    district: str | None = Field(None, max_length=80)
    state: str | None = Field(None, max_length=60)
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    about: str | None = Field(None, max_length=500)
    min_age: int = Field(18, ge=18, le=80)
    max_age: int = Field(60, ge=18, le=80)


class PhotoUrlIn(BaseModel):
    url: str


class PauseIn(BaseModel):
    active: bool
