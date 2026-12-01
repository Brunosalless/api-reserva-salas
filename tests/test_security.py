from datetime import datetime, timezone
from secrets import token_hex

import bcrypt
import jwt
import pytest

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


@pytest.fixture
def signing_key(monkeypatch):
    key = token_hex(32)
    monkeypatch.setenv("SECRET_KEY", key)
    monkeypatch.delenv("ALGORITHM", raising=False)
    monkeypatch.delenv("ACCESS_TOKEN_EXPIRE_MINUTES", raising=False)
    return key


@pytest.fixture
def claims():
    now = int(datetime.now(timezone.utc).timestamp())
    return {"sub": "42", "iat": now, "exp": now + 300}


def test_hash_password_uses_bcrypt_with_random_salt(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    password = " senha com acentuação "
    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash
    for password_hash in (first_hash, second_hash):
        assert bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    assert verify_password(password, first_hash)
    assert not verify_password(password.strip(), first_hash)


@pytest.mark.parametrize(
    "invalid_hash", ["", "invalid hash", "$2b$12$invalid", "inválido"]
)
def test_verify_password_rejects_invalid_hash(invalid_hash):
    assert not verify_password("password", invalid_hash)


def test_hash_password_rejects_input_over_bcrypt_byte_limit():
    with pytest.raises(ValueError):
        hash_password("á" * 37)


def test_create_access_token_signs_user_id_and_expires_in_one_hour(signing_key):
    before = int(datetime.now(timezone.utc).timestamp())
    token = create_access_token(42)
    after = int(datetime.now(timezone.utc).timestamp())

    payload = jwt.decode(token, signing_key, algorithms=["HS256"])
    assert payload["sub"] == "42"
    assert before <= payload["iat"] <= after
    assert payload["exp"] - payload["iat"] == 60 * 60
    assert decode_access_token(token) == payload


def test_access_token_honors_algorithm_and_expiration(signing_key, monkeypatch):
    monkeypatch.setenv("ALGORITHM", "HS512")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15")

    token = create_access_token(42)
    payload = jwt.decode(token, signing_key, algorithms=["HS512"])

    assert payload["exp"] - payload["iat"] == 15 * 60
    assert decode_access_token(token) == payload


def test_decode_access_token_accepts_valid_token(signing_key, claims):
    token = jwt.encode(claims, signing_key, algorithm="HS256")

    assert decode_access_token(token) == claims


def test_decode_access_token_rejects_expired_token(signing_key, claims):
    expired_claims = {**claims, "iat": claims["iat"] - 600, "exp": claims["iat"] - 300}
    token = jwt.encode(expired_claims, signing_key, algorithm="HS256")

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_decode_access_token_rejects_tampered_payload(signing_key, claims):
    token = jwt.encode(claims, signing_key, algorithm="HS256")
    altered_token = jwt.encode({**claims, "sub": "43"}, signing_key, algorithm="HS256")
    header, _, signature = token.split(".")
    _, altered_payload, _ = altered_token.split(".")

    with pytest.raises(jwt.InvalidSignatureError):
        decode_access_token(f"{header}.{altered_payload}.{signature}")


def test_decode_access_token_rejects_signature_from_another_key(signing_key, claims):
    token = jwt.encode(claims, token_hex(32), algorithm="HS256")

    with pytest.raises(jwt.InvalidSignatureError):
        decode_access_token(token)


def test_decode_access_token_rejects_other_algorithm(signing_key, claims):
    token = jwt.encode(claims, signing_key, algorithm="HS384")

    with pytest.raises(jwt.InvalidAlgorithmError):
        decode_access_token(token)


def test_decode_access_token_rejects_malformed_token(signing_key):
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("malformed token")


@pytest.mark.parametrize("missing_claim", ["sub", "iat", "exp"])
def test_decode_access_token_rejects_missing_claim(signing_key, claims, missing_claim):
    del claims[missing_claim]
    token = jwt.encode(claims, signing_key, algorithm="HS256")

    with pytest.raises(jwt.MissingRequiredClaimError):
        decode_access_token(token)


@pytest.mark.parametrize("subject", ["", " ", "0", "-1", "042", "user-42", 42])
def test_decode_access_token_rejects_invalid_user_id(signing_key, claims, subject):
    token = jwt.encode({**claims, "sub": subject}, signing_key, algorithm="HS256")

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)


@pytest.mark.parametrize(
    ("claim", "convert"), [("iat", bool), ("iat", str), ("exp", float), ("exp", str)]
)
def test_decode_requires_integer_dates(signing_key, claims, claim, convert):
    claims[claim] = convert(claims[claim])
    token = jwt.encode(claims, signing_key, algorithm="HS256")

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)


@pytest.mark.parametrize("key", [None, "  ", "short"])
def test_create_access_token_requires_signing_key(signing_key, monkeypatch, key):
    if key is None:
        monkeypatch.delenv("SECRET_KEY")
    else:
        monkeypatch.setenv("SECRET_KEY", key)

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_access_token(42)


@pytest.mark.parametrize("duration", ["0", "-1", "invalid"])
def test_create_token_requires_positive_duration(signing_key, monkeypatch, duration):
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", duration)

    with pytest.raises(RuntimeError, match="ACCESS_TOKEN_EXPIRE_MINUTES"):
        create_access_token(42)
