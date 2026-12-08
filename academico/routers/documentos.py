from datetime import datetime, timezone
from http import HTTPStatus
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from academico.database import get_session
from academico.models import SolicitacaoDocumento
from academico.schemas import (
    CatalogoDocumentosResponse,
    ItemCatalogoDocumento,
    SolicitacaoDocumentoCreate,
    SolicitacaoDocumentoResponse,
    SolicitacoesDocumentoList,
)
from academico.security import CurrentUser, get_current_user
from academico.turma_client import buscar_aluno_por_usuario

router = APIRouter(prefix='/documentos', tags=['documentos'])

CATALOGO_DOCUMENTOS: list[ItemCatalogoDocumento] = [
    ItemCatalogoDocumento(
        codigo='DECLARACAO_MATRICULA',
        nome='Declaração de Matrícula',
        descricao='Comprova a matrícula ativa do aluno no período letivo vigente.',
        prazo_estimado='Até 2 dias úteis',
    ),
    ItemCatalogoDocumento(
        codigo='HISTORICO_ESCOLAR',
        nome='Histórico Escolar',
        descricao='Relatório completo de disciplinas cursadas, notas e frequência.',
        prazo_estimado='Até 3 dias úteis',
    ),
    ItemCatalogoDocumento(
        codigo='ATESTADO_FREQUENCIA',
        nome='Atestado de Frequência',
        descricao='Comprova a frequência acadêmica nas disciplinas do semestre.',
        prazo_estimado='Até 2 dias úteis',
    ),
    ItemCatalogoDocumento(
        codigo='DECLARACAO_VINCULO',
        nome='Declaração de Vínculo',
        descricao='Comprova o vínculo institucional do estudante com o curso.',
        prazo_estimado='Até 2 dias úteis',
    ),
]

CODIGOS_VALIDOS = {item.codigo for item in CATALOGO_DOCUMENTOS}


@router.get('/catalogo', response_model=CatalogoDocumentosResponse)
def listar_catalogo_documentos(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
):
    return {'documentos': CATALOGO_DOCUMENTOS}


@router.post(
    '/solicitacoes',
    status_code=HTTPStatus.CREATED,
    response_model=SolicitacaoDocumentoResponse,
)
def criar_solicitacao_documento(
    dados: SolicitacaoDocumentoCreate,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
):
    if dados.tipo_documento not in CODIGOS_VALIDOS:
        raise HTTPException(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            detail='Tipo de documento inválido. Consulte GET /documentos/catalogo',
        )

    aluno = buscar_aluno_por_usuario(current_user.id, current_user.token)
    try:
        aluno_id = UUID(str(aluno['id']))
    except (KeyError, ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=HTTPStatus.BAD_GATEWAY,
            detail='O serviço de turma retornou identificadores inválidos',
        ) from exc

    agora = datetime.now(timezone.utc).isoformat()
    solicitacao = SolicitacaoDocumento(
        usuario_id=current_user.id,
        aluno_id=aluno_id,
        tipo_documento=dados.tipo_documento,
        status='PENDENTE',
        observacao=dados.observacao,
        historico=[
            {
                'status': 'PENDENTE',
                'data': agora,
                'observacao': dados.observacao or 'Solicitação registrada',
            }
        ],
    )
    session.add(solicitacao)
    session.commit()
    session.refresh(solicitacao)

    return solicitacao


@router.get('/solicitacoes', response_model=SolicitacoesDocumentoList)
def listar_solicitacoes_documentos(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
    status: str | None = None,
    tipo_documento: str | None = None,
    protocolo: UUID | None = None,
):
    consulta = select(SolicitacaoDocumento)

    if not current_user.e_admin:
        consulta = consulta.where(
            SolicitacaoDocumento.usuario_id == current_user.id
        )

    if status is not None:
        consulta = consulta.where(SolicitacaoDocumento.status == status)

    if tipo_documento is not None:
        consulta = consulta.where(
            SolicitacaoDocumento.tipo_documento == tipo_documento
        )

    if protocolo is not None:
        consulta = consulta.where(SolicitacaoDocumento.protocolo == protocolo)

    consulta = consulta.order_by(SolicitacaoDocumento.criado_em.desc())
    solicitacoes = session.scalars(consulta).all()

    return {'solicitacoes': solicitacoes}


def _buscar_solicitacao_autorizada(
    protocolo: UUID,
    current_user: CurrentUser,
    session: Session,
) -> SolicitacaoDocumento:
    solicitacao = session.scalar(
        select(SolicitacaoDocumento).where(
            SolicitacaoDocumento.protocolo == protocolo
        )
    )
    if solicitacao is None or (
        not current_user.e_admin and solicitacao.usuario_id != current_user.id
    ):
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail='Solicitação de documento não encontrada',
        )
    return solicitacao


@router.get(
    '/solicitacoes/{protocolo}',
    response_model=SolicitacaoDocumentoResponse,
)
def consultar_solicitacao_documento(
    protocolo: UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
):
    return _buscar_solicitacao_autorizada(protocolo, current_user, session)


@router.get('/solicitacoes/{protocolo}/arquivo')
def baixar_arquivo_documento(
    protocolo: UUID,
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
):
    solicitacao = _buscar_solicitacao_autorizada(
        protocolo, current_user, session
    )

    if solicitacao.status != 'DISPONIVEL':
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT,
            detail='Documento ainda não está disponível para download',
        )

    if solicitacao.arquivo_caminho:
        caminho = Path(solicitacao.arquivo_caminho)
        if caminho.is_file():
            return FileResponse(
                str(caminho),
                filename=solicitacao.arquivo_nome or caminho.name,
                media_type=solicitacao.arquivo_mime
                or 'application/octet-stream',
            )

    conteudo = (
        f'Episteme - Documento Acadêmico\n'
        f'Protocolo: {solicitacao.protocolo}\n'
        f'Tipo: {solicitacao.tipo_documento}\n'
        f'Aluno ID: {solicitacao.aluno_id}\n'
        f'Status: {solicitacao.status}\n'
        f'Emitido em: {solicitacao.atualizado_em.isoformat()}\n'
    )
    nome = solicitacao.arquivo_nome or f'{solicitacao.tipo_documento.lower()}-{solicitacao.protocolo}.txt'
    return Response(
        content=conteudo.encode('utf-8'),
        media_type='text/plain; charset=utf-8',
        headers={'Content-Disposition': f'attachment; filename="{nome}"'},
    )
