"""Cria os usuarios de exemplo quando o banco esta vazio.

Uso apenas em aula: todos os usuarios de exemplo tem a mesma senha
(variavel SENHA_EXEMPLO). Em producao, rode com DADOS_EXEMPLO=0.
"""
import os

from sqlalchemy.orm import Session

from app.usuarios import servico as usuarios
from app.usuarios.esquemas import UsuarioCriar

SENHA = os.getenv("SENHA_EXEMPLO", "Helpdesk2026")


def carregar(db: Session) -> None:
    if usuarios.listar(db):
        return
    novo = lambda nome, email, perfil: usuarios.criar(db, UsuarioCriar(nome=nome, email=email, perfil=perfil, senha=SENHA))
    # A ordem importa: os ids (1 a 5) serao usados pelo servico de Chamados.
    novo("Admin TI", "admin@empresa.com", "admin")      # id 1
    novo("Ana Souza", "ana@empresa.com", "solicitante")  # id 2
    novo("Bruno Lima", "bruno@empresa.com", "solicitante")  # id 3
    novo("Carla Dias", "carla@empresa.com", "tecnico")  # id 4
    novo("Diego Rocha", "diego@empresa.com", "tecnico")  # id 5