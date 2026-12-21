from pydantic import BaseModel, Field


class MessageIn(BaseModel):
    body: str = Field(max_length=1000)


class BlockIn(BaseModel):
    user_id: str
    reason: str | None = Field(None, max_length=200)
