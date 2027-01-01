"""Owner-scoped queries and transactional writes shared by item routes."""

from contextlib import contextmanager

from sqlalchemy import select

from .models import Item


def owned_items(user):
    return select(Item).where(Item.owner_id == user.id)


def page(db, user, limit, offset, *, completed=None):
    query = owned_items(user)
    if completed is not None:
        query = query.where(Item.completed == completed)
    return db.scalars(query.order_by(Item.id).offset(offset).limit(limit)).all()


@contextmanager
def write_transaction(db):
    # Authentication may already have started the session's transaction.
    try:
        yield
        db.commit()
    except Exception:
        db.rollback()
        raise
