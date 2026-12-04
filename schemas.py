from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

Especie = Literal["cachorro", "gato", "ave", "roedor", "outro"]


# --- TUTORES ---


class TutorBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    nome: str = Field(min_length=2, max_length=100)
    telefone: str = Field(min_length=1, max_length=20)
    email: EmailStr


class TutorCreate(TutorBase):
    pass


# --- PETS ---


class PetBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    nome: str = Field(min_length=2, max_length=60)
    especie: Especie
    raca: Optional[str] = Field(default=None, max_length=60)
    data_nascimento: date
    peso_kg: float = Field(gt=0, le=200)
    tutor_id: int

    @field_validator("data_nascimento")
    @classmethod
    def validar_data_nascimento(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("A data de nascimento não pode ser no futuro.")
        return v


class PetCreate(PetBase):
    pass


# --- AUTENTICAÇÃO ---


class LoginSchema(BaseModel):
    email: EmailStr
    senha: str


class TokenResponse(BaseModel):
    token: str
    tipo: str = "Bearer"
    expira_em: str
