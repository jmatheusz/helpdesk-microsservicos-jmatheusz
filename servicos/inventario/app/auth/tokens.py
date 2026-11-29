"""Validacao dos tokens JWT (o Inventario so confere, quem emite e o servico de Usuarios)."""
from dataclasses import dataclass

import jwt

from app.config import JWT_ALGORITMO, JWT_EMISSOR, JWT_SEGREDO


class TokenInvalido(Exception):
    pass


@dataclass
class DadosDoToken:
    id: int
    perfil: str


def ler(token: str) -> DadosDoToken:
    """Devolve id e perfil do token, ou lanca TokenInvalido."""
    try:
        dados = jwt.decode(
            token, JWT_SEGREDO, algorithms=[JWT_ALGORITMO], issuer=JWT_EMISSOR,
            options={"require": ["exp", "iat", "sub", "iss", "perfil"]},
        )
        return DadosDoToken(id=int(dados["sub"]), perfil=str(dados["perfil"]))
    except (jwt.PyJWTError, ValueError) as erro:
        raise TokenInvalido() from erro