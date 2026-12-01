import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import bcrypt
import jwt
from dotenv import load_dotenv
from jwt.exceptions import InvalidSubjectError


load_dotenv(Path(__file__).resolve().parents[2] / ".env", override=False)

_JWT_MIN_KEY_BYTES = {"HS256": 32, "HS384": 48, "HS512": 64}


def hash_password(password: str) -> str:
    """Gere um hash bcrypt com salt aleatório para uma senha em texto."""
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > 72:
        raise ValueError("A senha não pode ultrapassar 72 bytes.")

    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, hashed_password: str) -> bool:
    """Compare uma senha com seu hash bcrypt, retornando False para hashes inválidos."""
    if not isinstance(password, str) or not isinstance(hashed_password, str):
        return False

    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("ascii"))
    except ValueError:
        return False


def _jwt_signing_config() -> tuple[bytes, str]:
    algorithm = os.getenv("ALGORITHM", "").strip() or "HS256"
    min_key_bytes = _JWT_MIN_KEY_BYTES.get(algorithm)
    if min_key_bytes is None:
        raise RuntimeError("ALGORITHM deve ser HS256, HS384 ou HS512.")

    secret = os.getenv("SECRET_KEY", "")
    key = secret.encode("utf-8")
    if not secret.strip() or len(key) < min_key_bytes:
        raise RuntimeError(f"SECRET_KEY deve ter ao menos {min_key_bytes} bytes para {algorithm}.")

    return key, algorithm


def create_access_token(user_id: int) -> str:
    """Gere um JWT para o ID inteiro positivo de um usuário."""
    if type(user_id) is not int or user_id <= 0:
        raise ValueError("O identificador do usuário deve ser um inteiro positivo.")

    key, algorithm = _jwt_signing_config()
    issued_at = datetime.now(timezone.utc)
    try:
        minutes = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "").strip() or "60")
        if minutes <= 0:
            raise ValueError
        expires_at = issued_at + timedelta(minutes=minutes)
    except (ValueError, OverflowError) as exc:
        raise RuntimeError(
            "ACCESS_TOKEN_EXPIRE_MINUTES deve ser um inteiro positivo válido."
        ) from exc

    return jwt.encode(
        {"sub": str(user_id), "iat": issued_at, "exp": expires_at},
        key,
        algorithm=algorithm,
    )


def decode_access_token(token: str) -> dict[str, Any]:
    """Valide um JWT e retorne seus dados, incluindo sub, iat e exp."""
    key, algorithm = _jwt_signing_config()
    if not isinstance(token, str) or not token.isascii():
        raise jwt.DecodeError("Token JWT inválido.")

    payload = jwt.decode(
        token, key, algorithms=[algorithm], options={"require": ["sub", "iat", "exp"]}
    )
    if re.fullmatch(r"[1-9][0-9]*", payload["sub"]) is None:
        raise InvalidSubjectError("O identificador do usuário no token é inválido.")

    issued_at, expires_at = payload["iat"], payload["exp"]
    if type(issued_at) is not int or type(expires_at) is not int or expires_at <= issued_at:
        raise jwt.InvalidTokenError("As datas de emissão e expiração do token são inválidas.")

    return payload
