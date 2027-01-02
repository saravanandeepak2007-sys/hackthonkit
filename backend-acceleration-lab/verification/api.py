"""Disposable loopback-only API fixture; never connects to hosted services."""
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Path, Query, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict
from sqlmodel import Field, Session, SQLModel, create_engine, select
from sqlalchemy.pool import StaticPool


# Preserve all previously representable IDs, including zero and negative IDs.
# Python integers are unbounded; SQLite INTEGER bindings are signed 64-bit.
MIN_ITEM_ID = -(2**63)
MAX_ITEM_ID = 2**63 - 1
ItemID = Annotated[int, Path(ge=MIN_ITEM_ID, le=MAX_ITEM_ID,
                           description="Signed 64-bit SQLite item identifier")]


class Item(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(min_length=1, max_length=80)
    done: bool = False


class ItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=80)
    done: bool = False


class ItemPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=80)
    done: bool = False


class ItemOutput(ItemInput):
    id: int


class Health(BaseModel):
    status: Literal["mock-ok"]


class Error(BaseModel):
    detail: str


def create_app(database_url="sqlite://", seed=False):
    options = {"connect_args": {"check_same_thread": False}}
    if database_url == "sqlite://":
        options["poolclass"] = StaticPool
    engine = create_engine(database_url, **options)

    @asynccontextmanager
    async def lifespan(app):
        SQLModel.metadata.create_all(engine)
        if seed:
            with Session(engine) as session:
                if session.get(Item, 1) is None:
                    session.add(Item(name="Mock rehearsal item"))
                    session.commit()
        yield
        engine.dispose()

    app = FastAPI(title="Disposable Backend Mock", lifespan=lifespan)

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def index():
        return '<!doctype html><title>Backend rehearsal</title><h1>Backend rehearsal</h1>'

    @app.get("/health", response_model=Health, operation_id="health")
    def health():
        return {"status": "mock-ok"}

    @app.get("/items", response_model=list[ItemOutput], operation_id="listItems")
    def list_items(q: str | None = Query(default=None, max_length=80)):
        with Session(engine) as session:
            items = session.exec(select(Item).order_by(Item.id)).all()
            return [item for item in items if q is None or q in item.name]

    @app.post("/items", response_model=ItemOutput, status_code=201,
              responses={400: {"model": Error, "description": "Request body cannot be decoded"}},
              operation_id="createItem")
    def create_item(body: ItemInput):
        with Session(engine) as session:
            item = Item.model_validate(body)
            session.add(item)
            session.commit()
            session.refresh(item)
            return item

    @app.get("/items/{item_id}", response_model=ItemOutput,
             responses={404: {"model": Error}}, operation_id="getItem")
    def get_item(item_id: ItemID):
        with Session(engine) as session:
            item = session.get(Item, item_id)
            if item is None:
                raise HTTPException(404, "Item not found")
            return item

    @app.patch("/items/{item_id}", response_model=ItemOutput,
               responses={400: {"model": Error, "description": "Request body cannot be decoded"},
                          404: {"model": Error}}, operation_id="updateItem")
    def update_item(item_id: ItemID, body: ItemPatch):
        with Session(engine) as session:
            item = session.get(Item, item_id)
            if item is None:
                raise HTTPException(404, "Item not found")
            item.sqlmodel_update(body.model_dump(exclude_unset=True))
            session.add(item)
            session.commit()
            session.refresh(item)
            return item

    @app.delete("/items/{item_id}", status_code=204,
                responses={404: {"model": Error}}, operation_id="deleteItem")
    def delete_item(item_id: ItemID):
        with Session(engine) as session:
            item = session.get(Item, item_id)
            if item is None:
                raise HTTPException(404, "Item not found")
            session.delete(item)
            session.commit()
        return Response(status_code=204)

    return app


app = create_app(seed=True)
