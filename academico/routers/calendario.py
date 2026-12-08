from datetime import datetime, timezone
from http import HTTPStatus
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from academico.database import get_session
from academico.models import EventoCalendario
from academico.schemas import (
    EventoCalendarioCreate,
    EventoCalendarioResponse,
    EventoCalendarioUpdate,
    EventosCalendarioList,
    Mensagem,
)
from academico.security import CurrentUser, exigir_admin, get_current_user

router = APIRouter(prefix='/calendario', tags=['calendario'])


@router.get('/eventos', response_model=EventosCalendarioList)
def listar_eventos_calendario(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
    periodo_letivo: str | None = None,
    tipo: str | None = None,
    curso_id: UUID | None = None,
    apenas_futuros: bool = False,
):
    consulta = select(EventoCalendario)

    if not current_user.e_admin:
        consulta = consulta.where(EventoCalendario.publico.is_(True))

    if periodo_letivo is not None:
        consulta = consulta.where(
            EventoCalendario.periodo_letivo == periodo_letivo
        )

    if tipo is not None:
        consulta = consulta.where(EventoCalendario.tipo == tipo)

    if curso_id is not None:
        consulta = consulta.where(
            (EventoCalendario.curso_id == curso_id)
            | (EventoCalendario.curso_id.is_(None))
        )

    consulta = consulta.order_by(EventoCalendario.data_inicio.asc())
    eventos = list(session.scalars(consulta).all())
    if apenas_futuros:
        agora = datetime.now(timezone.utc)
        eventos = [
            e
            for e in eventos
            if (
                e.data_fim.replace(tzinfo=timezone.utc)
                if e.data_fim.tzinfo is None
                else e.data_fim.astimezone(timezone.utc)
            )
            >= agora
        ]
    return {'eventos': eventos}


@router.get('/eventos/{evento_id}', response_model=EventoCalendarioResponse)
def consultar_evento_calendario(
    evento_id: UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
):
    evento = session.get(EventoCalendario, evento_id)
    if evento is None or (not current_user.e_admin and not evento.publico):
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail='Evento de calendário não encontrado',
        )
    return evento


@router.post(
    '/eventos',
    status_code=HTTPStatus.CREATED,
    response_model=EventoCalendarioResponse,
)
def criar_evento_calendario(
    dados: EventoCalendarioCreate,
    current_user: Annotated[CurrentUser, Depends(exigir_admin)],
    session: Annotated[Session, Depends(get_session)],
):
    if dados.data_fim < dados.data_inicio:
        raise HTTPException(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            detail='A data de término deve ser igual ou posterior à data de início',
        )

    evento = EventoCalendario(
        titulo=dados.titulo,
        tipo=dados.tipo,
        data_inicio=dados.data_inicio,
        data_fim=dados.data_fim,
        periodo_letivo=dados.periodo_letivo,
        descricao=dados.descricao,
        curso_id=dados.curso_id,
        publico=dados.publico,
    )
    session.add(evento)
    session.commit()
    session.refresh(evento)
    return evento


@router.put('/eventos/{evento_id}', response_model=EventoCalendarioResponse)
@router.patch('/eventos/{evento_id}', response_model=EventoCalendarioResponse)
def atualizar_evento_calendario(
    evento_id: UUID,
    dados: EventoCalendarioUpdate,
    current_user: Annotated[CurrentUser, Depends(exigir_admin)],
    session: Annotated[Session, Depends(get_session)],
):
    evento = session.get(EventoCalendario, evento_id)
    if evento is None:
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail='Evento de calendário não encontrado',
        )

    atualizacoes = dados.model_dump(exclude_unset=True)
    nova_inicio = atualizacoes.get('data_inicio', evento.data_inicio)
    nova_fim = atualizacoes.get('data_fim', evento.data_fim)
    if nova_fim < nova_inicio:
        raise HTTPException(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            detail='A data de término deve ser igual ou posterior à data de início',
        )

    for campo, valor in atualizacoes.items():
        setattr(evento, campo, valor)

    session.commit()
    session.refresh(evento)
    return evento


@router.delete('/eventos/{evento_id}', response_model=Mensagem)
def deletar_evento_calendario(
    evento_id: UUID,
    current_user: Annotated[CurrentUser, Depends(exigir_admin)],
    session: Annotated[Session, Depends(get_session)],
):
    evento = session.get(EventoCalendario, evento_id)
    if evento is None:
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail='Evento de calendário não encontrado',
        )

    session.delete(evento)
    session.commit()
    return {'mensagem': 'Evento de calendário deletado'}
