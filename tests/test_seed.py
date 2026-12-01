import bcrypt
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def seed_database(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    monkeypatch.setenv("ADMIN_EMAIL", " ADMIN@EXAMPLE.COM ")
    monkeypatch.setenv("ADMIN_PASSWORD", " senha de teste ")
    monkeypatch.setenv("SECRET_KEY", "")

    from app.database import Base
    from scripts import seed

    engine = create_engine("sqlite://")
    sessions = sessionmaker(bind=engine)
    monkeypatch.setattr(seed, "SessionLocal", sessions)
    try:
        Base.metadata.create_all(engine)
        yield seed, sessions
    finally:
        engine.dispose()


def test_seed_creates_admin_and_preserves_data_on_rerun(seed_database, monkeypatch):
    from app.core.security import verify_password
    from app.models import Room, User

    seed, sessions = seed_database
    with sessions.begin() as db:
        db.add(Room(nome="Sala A", capacidade=10, localizacao="Bloco A"))

    seed.main()

    with sessions() as db:
        admin = db.scalars(select(User)).one()
        assert admin.nome == "Administrador"
        assert admin.email == "admin@example.com"
        assert admin.papel == "admin"
        assert verify_password(" senha de teste ", admin.senha_hash)
        admin_id, original_hash = admin.id, admin.senha_hash

    monkeypatch.setenv("ADMIN_PASSWORD", "outra senha de teste")
    seed.main()

    with sessions() as db:
        admin = db.scalars(select(User)).one()
        assert (admin.id, admin.senha_hash) == (admin_id, original_hash)
        room = db.scalars(select(Room)).one()
        assert (room.nome, room.capacidade, room.localizacao) == ("Sala A", 10, "Bloco A")


def test_seed_preserves_existing_legacy_bcrypt_hash(seed_database):
    from app.core.security import verify_password
    from app.models import User

    seed, sessions = seed_database
    password = "senha anterior"
    legacy_hash = bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt(rounds=4)
    ).decode("utf-8")
    with sessions.begin() as db:
        db.add(User(
            nome="Administrador",
            email="admin@example.com",
            senha_hash=legacy_hash,
            papel="admin",
        ))

    seed.main()

    with sessions() as db:
        admin = db.scalars(select(User)).one()
        assert admin.senha_hash == legacy_hash
        assert verify_password(password, admin.senha_hash)
