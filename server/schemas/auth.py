from pydantic import BaseModel, Field


class LoginBody(BaseModel):
    username: str
    password: str


class PasswordBody(BaseModel):
    old_password: str
    new_password: str = Field(min_length=5)
