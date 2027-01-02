from sqlmodel import Session, SQLModel, create_engine, select
from api import Item


def test_sqlmodel_crud_and_disk_persistence(tmp_path):
    url = f'sqlite:///{(tmp_path / "sqlmodel.sqlite3").as_posix()}'
    engine = create_engine(url)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        item = Item(name="stored")
        session.add(item)
        session.commit()
        session.refresh(item)
        item_id = item.id
    engine.dispose()
    reopened = create_engine(url)
    with Session(reopened) as session:
        item = session.get(Item, item_id)
        assert item.name == "stored" and item.done is False
        item.done = True
        session.add(item)
        session.commit()
    with Session(reopened) as session:
        item = session.get(Item, item_id)
        assert item.done is True
        session.delete(item)
        session.commit()
    reopened.dispose()
    final = create_engine(url)
    with Session(final) as session:
        assert session.exec(select(Item)).all() == []
    final.dispose()
