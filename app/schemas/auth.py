from pydantic import BaseModel, Field


class Credentials(BaseModel):
    phone: str
    password: str = Field(max_length=72)   # bcrypt limit


class TokenOut(BaseModel):
    token: str
