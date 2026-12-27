import re
import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

_USERNAME = re.compile(r"^[a-z0-9_]{3,30}$")


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    display_name: str | None
    username: str | None
    bio: str | None
    locale: str


class ProfileUpdate(StrictModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=80)
    username: str | None = None
    bio: str | None = Field(default=None, max_length=500)
    locale: str | None = Field(default=None, pattern=r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$")

    @field_validator("username")
    @classmethod
    def _username(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.lower()
        if not _USERNAME.match(value):
            raise ValueError("use 3 to 30 lowercase letters, digits or underscores")
        return value


class OrganizationCreate(StrictModel):
    kind: Literal["agency", "developer", "landlord"]
    name: str = Field(min_length=2, max_length=120)
    country_code: str | None = Field(default=None, pattern=r"^[A-Za-z]{2}$")


class OrganizationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: str
    name: str
    slug: str
    country_code: str | None
    verification_status: str
