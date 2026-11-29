"""HelpDesk TI - API Gateway.

Único ponto de entrada do sistema (porta 8000). Serve a tela e encaminha cada
rota para o serviço dono dela. Não tem banco nem regra de negócio.
"""
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import CHAMADOS_URL, INVENTARIO_URL, TIMEOUT_SEGUNDOS, USUARIOS_URL
from app.seguranca_http import CabecalhosDeSeguranca

# Qual serviço cuida de cada prefixo de rota
DESTINOS = {
    "auth": USUARIOS_URL,
    "usuarios": USUARIOS_URL,
    "ativos": INVENTARIO_URL,
    "chamados": CHAMADOS_URL,
    "notificacoes": CHAMADOS_URL,
}
METODOS = ["GET", "POST", "PUT", "PATCH", "DELETE"]
CABECALHOS_DE_ENTRADA = ("authorization", "content-type", "accept")
CABECALHOS_DE_SAIDA = ("content-type", "www-authenticate")


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    app.state.cliente = httpx.AsyncClient(timeout=TIMEOUT_SEGUNDOS)
    yield
    await app.state.cliente.aclose()


app = FastAPI(
    title="HelpDesk TI - API Gateway", version="4.0.0", lifespan=ciclo_de_vida,
    docs_url=None, redoc_url=None, openapi_url=None,
)
app.add_middleware(CabecalhosDeSeguranca)


def criar_rota(destino: str):
    async def encaminhar(request: Request) -> Response:
        url = destino + request.url.path
        if request.url.query:
            url += "?" + request.url.query
        cabecalhos = {k: v for k, v in request.headers.items() if k.lower() in CABECALHOS_DE_ENTRADA}
        if request.client:
            cabecalhos["X-Forwarded-For"] = request.client.host  # o serviço vê o IP real de quem chamou
        try:
            resposta = await app.state.cliente.request(
                request.method, url, headers=cabecalhos, content=await request.body()
            )
        except httpx.HTTPError:
            return JSONResponse(
                status_code=503,
                content={"detail": "O serviço está indisponível no momento. Tente novamente em instantes."},
            )
        saida = {k: v for k, v in resposta.headers.items() if k.lower() in CABECALHOS_DE_SAIDA}
        return Response(content=resposta.content, status_code=resposta.status_code, headers=saida)

    return encaminhar


for prefixo, destino in DESTINOS.items():
    rota = criar_rota(destino)
    app.add_api_route(f"/{prefixo}", rota, methods=METODOS, include_in_schema=False)
    app.add_api_route(f"/{prefixo}/{{caminho:path}}", rota, methods=METODOS, include_in_schema=False)


@app.get("/saude", include_in_schema=False)
def saude():
    return {"status": "ok"}


# A tela (index.html, app.js, estilo.css). Fica por último, para não esconder as rotas acima.
app.mount("/", StaticFiles(directory=Path(__file__).parent / "web", html=True), name="tela")