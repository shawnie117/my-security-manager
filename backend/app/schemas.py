from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

USERNAME_PATTERN = r"^[A-Za-z0-9_.-]+$"


def _normalize_optional_url(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    if not (value.startswith("http://") or value.startswith("https://")):
        raise ValueError("site_url must start with http:// or https://")
    return value


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=USERNAME_PATTERN)
    password: str = Field(min_length=12, max_length=256)


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=32)
    password: str = Field(min_length=1, max_length=256)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str


class EntryIn(BaseModel):
    site_name: str = Field(min_length=1, max_length=200)
    site_url: str | None = Field(default=None, max_length=500)
    username: str = Field(default="", max_length=200)
    password: str = Field(min_length=1, max_length=512)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("site_url")
    @classmethod
    def check_site_url(cls, value: str | None) -> str | None:
        return _normalize_optional_url(value)


class EntryUpdate(BaseModel):
    site_name: str | None = Field(default=None, min_length=1, max_length=200)
    site_url: str | None = Field(default=None, max_length=500)
    username: str | None = Field(default=None, max_length=200)
    password: str | None = Field(default=None, min_length=1, max_length=512)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("site_url")
    @classmethod
    def check_site_url(cls, value: str | None) -> str | None:
        return _normalize_optional_url(value)


class EntryListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    site_name: str
    site_url: str | None
    username: str
    strength: int
    updated_at: datetime


class EntryDetail(EntryListItem):
    notes: str | None
    created_at: datetime


class PasswordOut(BaseModel):
    password: str


class GeneratedPasswordOut(BaseModel):
    password: str
    strength: int
