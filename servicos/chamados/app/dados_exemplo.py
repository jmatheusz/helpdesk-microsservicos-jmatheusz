"""Cria os chamados de exemplo quando o banco está vazio (uso apenas em aula).

Os ids usados aqui vêm dos outros serviços (dados de exemplo deles):
usuários: 2 = Ana, 3 = Bruno, 4 = Carla (técnica); equipamentos: 1 = PC, 2 = impressora.
"""
from datetime import datetime

from sqlalchemy.orm import Session

from app.chamados import repositorio, servico
from app.chamados.modelos import Chamado
from app.notificacoes import servico as notificacoes


def carregar(db: Session) -> None:
    if repositorio.listar(db):
        return
    agora = datetime.now()

    def criar(titulo, descricao, prioridade, solicitante_id, ativo_id=None, tecnico_id=None):
        chamado = repositorio.salvar(db, Chamado(
            titulo=titulo, descricao=descricao, prioridade=prioridade,
            status="em_atendimento" if tecnico_id else "aberto",
            solicitante_id=solicitante_id, tecnico_id=tecnico_id, ativo_id=ativo_id,
            criado_em=agora, prazo_sla=servico.calcular_prazo(prioridade, agora),
        ))
        notificacoes.notificar(
            db, "ChamadoAberto", solicitante_id,
            f"Seu chamado #{chamado.id} foi aberto. Prazo: {chamado.prazo_sla:%d/%m %H:%M}.",
        )
        if tecnico_id:
            notificacoes.notificar(
                db, "ChamadoAtribuido", tecnico_id, f"O chamado #{chamado.id} foi atribuído a você."
            )

    criar("Computador não liga", "Apertei o botão e nada acontece.", "alta", solicitante_id=2, ativo_id=1, tecnico_id=4)
    criar("Impressora atolando papel", "Atola a cada 3 folhas.", "media", solicitante_id=3, ativo_id=2)
    criar("Acesso ao sistema de RH", "Preciso de acesso para a nova estagiária.", "baixa", solicitante_id=3)