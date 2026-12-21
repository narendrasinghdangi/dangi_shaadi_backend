from typing import Literal

from pydantic import BaseModel


class SwipeIn(BaseModel):
    to_id: str
    action: Literal["like", "pass"]
