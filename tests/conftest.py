import pytest
from dotenv import load_dotenv
from sqlalchemy import select

from config.db.database import get_engine, get_session
from config.db.models import Base, BloodCenter, BloodType
from utils import load_fixture

load_dotenv()


@pytest.fixture(autouse=True)
def before():
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    with get_session() as session:
        for name in ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"):
            if session.scalar(select(BloodType).where(BloodType.name == name)) is None:
                session.add(BloodType(name=name))

        if (
            session.scalar(select(BloodCenter).where(BloodCenter.name == "Hemoba"))
            is None
        ):
            session.add(BloodCenter(name="Hemoba"))

        session.commit()

    try:
        yield engine
    finally:
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def hemoba_html():
    return load_fixture("hemoba/example1.html")


@pytest.fixture
def hemoes_fixture():
    return load_fixture("hemoes/example.json")
