import hashlib, hmac, os, secrets, time
import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from db import User, database

router = APIRouter(prefix="/api")
secret = os.getenv("JWT_SECRET") or secrets.token_hex(32)


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=64, pattern=r"^\S+$")
    password: str = Field(min_length=8, max_length=128)


def digest(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt), 600000
    ).hex()


@router.post("/register", status_code=201)
def register(data: Credentials, db: Session = Depends(database)):
    salt = secrets.token_hex(16)
    db.add(
        User(
            username=data.username,
            password_hash=salt + ":" + digest(data.password, salt),
        )
    )
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "用户名已存在")
    return {"username": data.username}


@router.post("/login")
def login(data: Credentials, db: Session = Depends(database)):
    user = db.scalar(select(User).filter_by(username=data.username))
    if user:
        salt, value = user.password_hash.split(":")
        if hmac.compare_digest(value, digest(data.password, salt)):
            return {
                "token": jwt.encode(
                    {
                        "sub": str(user.id),
                        "version": user.version,
                        "exp": int(time.time()) + 86400,
                    },
                    secret,
                    algorithm="HS256",
                )
            }
    raise HTTPException(401, "用户名或密码错误")


def current(
    token: HTTPAuthorizationCredentials | None = Depends(HTTPBearer(auto_error=False)),
    db: Session = Depends(database),
):
    if token:
        try:
            payload = jwt.decode(token.credentials, secret, algorithms=["HS256"])
            user = db.get(User, int(payload["sub"]))
            if user and user.version == payload["version"]:
                return user
        except (jwt.InvalidTokenError, ValueError, KeyError):
            pass
    raise HTTPException(401, "请重新登录")


@router.get("/me")
def me(user: User = Depends(current)):
    return {"username": user.username}


@router.post("/logout")
def logout(user: User = Depends(current), db: Session = Depends(database)):
    user.version += 1
    db.commit()
    return {"ok": True}
