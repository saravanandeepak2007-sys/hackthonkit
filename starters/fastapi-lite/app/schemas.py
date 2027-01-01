from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator


class ItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=120, pattern=r"\S")
    completed: StrictBool = False

    @field_validator("title")
    @classmethod
    def trim_title(cls, value: str) -> str:
        # Field constraints apply to the submitted string, before normalization.
        title = value.strip()
        if not title:
            raise ValueError("Title must contain non-whitespace text")
        return title


class ItemOutput(ItemInput):
    model_config = ConfigDict(from_attributes=True)
    id: int


class Error(BaseModel):
    detail: str


class Health(BaseModel):
    status: str
