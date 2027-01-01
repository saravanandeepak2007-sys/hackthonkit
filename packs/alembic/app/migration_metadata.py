from sqlalchemy import Index

from .models import Item

Index("ix_items_owner_completed", Item.owner_id, Item.completed)
