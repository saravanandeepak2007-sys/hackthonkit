from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from .db import session
from .models import Item, User
from .schemas import Error, Health, ItemInput, ItemOutput
from .security import dummy_hash, password_hasher

router = APIRouter()
basic = HTTPBasic()


def get_db(request: Request):
    yield from session(request)


DB = Annotated[Session, Depends(get_db)]


def current_user(db: DB, credentials: Annotated[HTTPBasicCredentials, Depends(basic)]):
    user = db.scalar(select(User).where(User.username == credentials.username))
    valid = password_hasher.verify(credentials.password, user.password_hash if user else dummy_hash)
    if not user or not valid:
        raise HTTPException(401, "Invalid credentials", headers={"WWW-Authenticate": "Basic"})
    return user


USER = Annotated[User, Depends(current_user)]


def writable(user):
    if not user.can_write:
        raise HTTPException(403, "Write permission required")


def owned(db, user, item_id):
    item = db.scalar(select(Item).where(Item.id == item_id, Item.owner_id == user.id))
    if item is None:
        raise HTTPException(404, "Item not found")
    return item


errors = {code: {"model": Error} for code in (401, 403, 404, 500)}


@router.get("/health", response_model=Health, responses={503: {"model": Error}})
def health(db: DB):
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(503, "Database unavailable") from None
    return {"status": "ok"}


@router.get("/api/v1/items", response_model=list[ItemOutput], responses=errors)
def list_items(
    db: DB, user: USER, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)
):
    return db.scalars(
        select(Item).where(Item.owner_id == user.id).order_by(Item.id).offset(offset).limit(limit)
    ).all()


@router.post("/api/v1/items", response_model=ItemOutput, status_code=201, responses=errors)
def create_item(body: ItemInput, db: DB, user: USER):
    writable(user)
    item = Item(**body.model_dump(), owner_id=user.id)
    db.add(item)
    db.commit()
    return item


@router.get("/api/v1/items/{item_id}", response_model=ItemOutput, responses=errors)
def get_item(item_id: int, db: DB, user: USER):
    return owned(db, user, item_id)


@router.put("/api/v1/items/{item_id}", response_model=ItemOutput, responses=errors)
def update_item(item_id: int, body: ItemInput, db: DB, user: USER):
    writable(user)
    item = owned(db, user, item_id)
    item.title, item.completed = body.title, body.completed
    db.commit()
    return item


@router.delete("/api/v1/items/{item_id}", status_code=204, responses=errors)
def delete_item(item_id: int, db: DB, user: USER):
    writable(user)
    db.delete(owned(db, user, item_id))
    db.commit()
    return Response(status_code=204)
