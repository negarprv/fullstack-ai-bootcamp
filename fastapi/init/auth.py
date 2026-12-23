from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from database import Account, Database
from tokens import SECRET, issue_token, read_token

router = APIRouter()
passwords = PasswordHash.recommended()
bearer = OAuth2PasswordBearer(tokenUrl="login")


class Registration(BaseModel):
    username: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(min_length=8, max_length=128)


class Profile(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str


def unauthorized() -> HTTPException:
    return HTTPException(status_code=401, detail="Unauthorized", headers={"WWW-Authenticate": "Bearer"})


@router.post("/register", status_code=201, response_model=Profile)
async def register(data: Registration, db: Database) -> Account:
    account = Account(username=data.username, password_hash=passwords.hash(data.password))
    db.add(account)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Username already exists")
    return account


@router.post("/login")
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: Database) -> dict[str, str]:
    account = await db.scalar(select(Account).where(Account.username == form.username))
    if account is None or not passwords.verify(form.password, account.password_hash):
        raise unauthorized()
    return {"access_token": issue_token(account.id, SECRET), "token_type": "bearer"}


async def current_user(token: Annotated[str, Depends(bearer)], db: Database) -> Account:
    user_id = read_token(token, SECRET)
    if user_id is None:
        raise unauthorized()
    account = await db.get(Account, user_id)
    if account is None:
        raise unauthorized()
    return account


@router.get("/me", response_model=Profile)
async def me(user: Annotated[Account, Depends(current_user)]) -> Account:
    return user
