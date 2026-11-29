"""Dependencias do FastAPI: exigem login e perfil sem consultar o banco de usuarios."""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth import tokens
from app.auth.tokens import DadosDoToken

esquema = HTTPBearer(auto_error=False)

NAO_AUTENTICADO = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Faca login para continuar.",
    headers={"WWW-Authenticate": "Bearer"},
)


def usuario_atual(credenciais: HTTPAuthorizationCredentials | None = Depends(esquema)) -> DadosDoToken:
    if credenciais is None or credenciais.scheme.lower() != "bearer":
        raise NAO_AUTENTICADO
    try:
        return tokens.ler(credenciais.credentials)
    except tokens.TokenInvalido:
        raise NAO_AUTENTICADO


def exigir_perfil(*perfis: str):
    """Libera a rota so para os perfis informados."""
    def verificar(usuario: DadosDoToken = Depends(usuario_atual)) -> DadosDoToken:
        if usuario.perfil not in perfis:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Voce nao tem permissao para esta acao.")
        return usuario
    return verificar