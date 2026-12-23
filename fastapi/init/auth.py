from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, Field

from database import Account, Database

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
    """TODO 3: store a new account with an Argon2 hash."""
    raise NotImplementedError


@router.post("/login")
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: Database) -> dict[str, str]:
    """TODO 4: verify credentials, then issue a bearer token."""
    raise NotImplementedError


async def current_user(token: Annotated[str, Depends(bearer)], db: Database) -> Account:
    """TODO 5: verify the token and load its owner."""
    raise NotImplementedError


@router.get("/me", response_model=Profile)
async def me(user: Annotated[Account, Depends(current_user)]) -> Account:
    return user
