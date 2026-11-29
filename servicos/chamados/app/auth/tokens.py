"""Validação dos tokens JWT (quem emite é o serviço de Usuários, aqui só conferimos)."""
from dataclasses import dataclass

import jwt

from app.config import JWT_ALGORITMO, JWT_EMISSOR, JWT_SEGREDO


class TokenInvalido(Exception):
    pass


@dataclass
class DadosDoToken:
    id: int
    perfil: str
    token: str  # o token original, para repassar aos outros serviços


def ler(token: str) -> DadosDoToken:
    """Devolve id, perfil e o próprio token, ou lança TokenInvalido."""
    try:
        dados = jwt.decode(
            token, JWT_SEGREDO, algorithms=[JWT_ALGORITMO], issuer=JWT_EMISSOR,
            options={"require": ["exp", "iat", "sub", "iss", "perfil"]},
        )
        return DadosDoToken(id=int(dados["sub"]), perfil=str(dados["perfil"]), token=token)
    except (jwt.PyJWTError, ValueError) as erro:
        raise TokenInvalido() from erro