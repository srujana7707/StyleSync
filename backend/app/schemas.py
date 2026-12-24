"""User-confirmed wardrobe fields. No model predictions are accepted here."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator, model_validator

from ml.train_classifier import LABEL_TO_ID


class Garment(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, str_max_length=200)

    category: str
    custom_category: str | None = None
    ownership_status: Literal["owned", "considering_purchase"]
    entry_method: Literal["manual", "photo", "screenshot"] = "manual"
    color: str | None = None
    size: str | None = None
    material: str | None = None
    pattern: str | None = None
    fit: str | None = None
    sleeve: str | None = None
    length: str | None = None
    price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    occasion: str | None = None
    comfort: str | None = None
    season: str | None = None

    @model_validator(mode="after")
    def check_category(self):
        if self.category == "Other":
            if not self.custom_category:
                raise ValueError("Other requires a custom category.")
        elif self.category not in LABEL_TO_ID or self.custom_category is not None:
            raise ValueError("Select a supported category or use Other.")
        return self


class CreateGarment(Garment):
    confirmed: StrictBool

    @field_validator("confirmed")
    @classmethod
    def require_confirmation(cls, value):
        if not value:
            raise ValueError("Confirm the garment before saving.")
        return value
