"""Chamadas HTTP aos outros serviços (Usuários e Inventário).

Toda chamada tem timeout e repassa o token do usuário (cabeçalho Authorization).
Se o outro serviço não responder, levanta ServicoIndisponivel (vira erro 503).
"""
import os

import httpx

from app.erros import NaoEncontrado, RegraDeNegocio

USUARIOS_URL = os.getenv("USUARIOS_URL", "http://usuarios:8000")
INVENTARIO_URL = os.getenv("INVENTARIO_URL", "http://inventario:8000")
TIMEOUT_SEGUNDOS = float(os.getenv("TIMEOUT_SEGUNDOS", "3"))


class ServicoIndisponivel(Exception):
    """O outro serviço está fora do ar, lento demais ou respondeu com erro."""


def _pedir(nome: str, url: str, token: str, params: dict | None = None) -> httpx.Response:
    try:
        return httpx.get(
            url, params=params, headers={"Authorization": f"Bearer {token}"}, timeout=TIMEOUT_SEGUNDOS
        )
    except httpx.HTTPError as erro:
        raise ServicoIndisponivel(
            f"O serviço de {nome} está indisponível no momento. Tente novamente em instantes."
        ) from erro


def obter_ativo(ativo_id: int, token: str) -> dict:
    """Confere se o equipamento existe no serviço de Inventário."""
    resposta = _pedir("Inventário", f"{INVENTARIO_URL}/ativos/{ativo_id}", token)
    if resposta.status_code == 404:
        raise NaoEncontrado(f"Equipamento {ativo_id} não encontrado.")
    if resposta.status_code != 200:
        raise ServicoIndisponivel("O serviço de Inventário respondeu com erro. Tente novamente em instantes.")
    return resposta.json()


def validar_tecnico(tecnico_id: int, token: str) -> int:
    """Confere, no serviço de Usuários, se o id é de um técnico."""
    resposta = _pedir("Usuários", f"{USUARIOS_URL}/usuarios", token, params={"perfil": "tecnico"})
    if resposta.status_code != 200:
        raise ServicoIndisponivel("O serviço de Usuários respondeu com erro. Tente novamente em instantes.")
    if tecnico_id not in [usuario["id"] for usuario in resposta.json()]:
        raise RegraDeNegocio(f"Usuário {tecnico_id} não é técnico ou não existe.")
    return tecnico_id