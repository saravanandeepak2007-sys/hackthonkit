from pydantic import BaseModel, ConfigDict, Field


class ItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=120)
    completed: bool = False


class ItemOutput(ItemInput):
    model_config = ConfigDict(from_attributes=True)
    id: int


class Error(BaseModel):
    detail: str


class Health(BaseModel):
    status: str
