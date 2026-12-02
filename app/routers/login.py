from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, verify_password
from app.database import get_db
from app.models.user import User
from app.schemas.login import LoginRequest, Token


router = APIRouter(prefix="/api", tags=["login"])


@router.post("/login", response_model=Token)
def login(dados: LoginRequest, db: Session = Depends(get_db)):
    email = dados.email.strip().lower()
    usuario = db.execute(select(User).where(User.email == email)).scalar_one_or_none()

    # mesma mensagem pros dois casos pra nao dar pra descobrir quais emails existem
    if usuario is None or not verify_password(dados.senha, usuario.senha_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha inválidos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(usuario.id)
    return Token(access_token=token)
