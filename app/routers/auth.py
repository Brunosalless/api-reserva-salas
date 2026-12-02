
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserRead
from app.core.security import hash_password


router = APIRouter(prefix="/api", tags=["usuarios"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED
)
def cadastrar_usuario(
    dados: UserCreate,
    db: Session = Depends(get_db)
):
    email_normalizado = str(dados.email).strip().lower()

    usuario_existente = db.execute(
        select(User).where(User.email == email_normalizado)
    ).scalar_one_or_none()

    if usuario_existente:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="E-mail já cadastrado"
        )

    novo_usuario = User(
        nome=dados.nome,
        email=email_normalizado,
        senha_hash=hash_password(dados.senha),
        papel="user"
    )

    db.add(novo_usuario)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="E-mail já cadastrado"
        )

    db.refresh(novo_usuario)

    return novo_usuario
