from http import HTTPStatus
import re
from typing import Annotated
import unicodedata
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from academico.database import get_session
from academico.models import Curso
from academico.schemas import (
    CursoCreate,
    CursoList,
    CursoPublic,
    CursoUpdate,
    FiltroPaginacao,
    Mensagem,
)
from academico.security import CurrentUser, exigir_admin

router = APIRouter(prefix='/cursos', tags=['cursos'])

STOPWORDS_CURSO = {'de', 'da', 'do', 'dos', 'das', 'e', 'em', 'para', 'com'}


def _gerar_codigo_curso(session: Session, nome: str) -> str:
    normalizado = unicodedata.normalize('NFKD', nome or '')
    ascii_nome = normalizado.encode('ascii', 'ignore').decode()
    palavras = [
        p
        for p in re.findall(r'[A-Za-z]+', ascii_nome)
        if p.lower() not in STOPWORDS_CURSO
    ]
    if len(palavras) >= 2:
        prefixo = ''.join(p[0] for p in palavras[:4]).upper()
    elif len(palavras) == 1:
        prefixo = palavras[0][:3].upper()
    else:
        prefixo = 'CUR'
    if len(prefixo) < 2:
        prefixo = 'CUR'

    existentes = [
        c for c in session.scalars(select(Curso.codigo)).all() if c
    ]
    existentes_set = {c.upper() for c in existentes}
    padrao = re.compile(rf'^{re.escape(prefixo)}(\d+)$', re.IGNORECASE)
    numeros = [
        int(match.group(1))
        for c in existentes
        if (match := padrao.match(c)) is not None
    ]
    proximo = max(numeros, default=0) + 1
    while f'{prefixo}{proximo:03d}' in existentes_set:
        proximo += 1
    return f'{prefixo}{proximo:03d}'


@router.post('/', status_code=HTTPStatus.CREATED, response_model=CursoPublic)
def create_curso(
    curso: CursoCreate,
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[CurrentUser, Depends(exigir_admin)],
):
    codigo_final = curso.codigo or _gerar_codigo_curso(session, curso.nome)

    db_curso = session.scalar(
        select(Curso).where(Curso.codigo == codigo_final)
    )

    if db_curso:
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT, detail='Curso já cadastrado'
        )

    db_curso = Curso(
        codigo=codigo_final,
        nome=curso.nome,
        tipo_formacao=curso.tipo_formacao,
        modalidade=curso.modalidade,
        nivel_academico=curso.nivel_academico,
        carga_horaria_total=curso.carga_horaria_total,
        campus=curso.campus,
        duracao=curso.duracao,
        documentacao=curso.documentacao,
        ativo=curso.ativo,
    )

    session.add(db_curso)
    session.commit()
    session.refresh(db_curso)

    return db_curso


@router.get('/', response_model=CursoList)
def read_cursos(
    filter: Annotated[FiltroPaginacao, Depends()],
    session: Annotated[Session, Depends(get_session)],
    busca: str | None = None,
    ativo: bool | None = None,
):
    consulta = select(Curso)
    if ativo is not None:
        consulta = consulta.where(Curso.ativo.is_(ativo))

    termo = (busca or '').strip().casefold()
    if termo:
        cursos = session.scalars(consulta).all()
        filtrados = [
            c
            for c in cursos
            if termo in (c.nome or '').casefold()
            or termo in (c.codigo or '').casefold()
        ]
        return {'cursos': filtrados[filter.offset : filter.offset + filter.limit]}

    cursos = session.scalars(
        consulta.offset(filter.offset).limit(filter.limit)
    ).all()
    return {'cursos': cursos}


@router.get('/{curso_id}', response_model=CursoPublic)
def read_curso(
    curso_id: UUID, session: Annotated[Session, Depends(get_session)]
):
    curso = session.scalar(select(Curso).where(Curso.id == curso_id))

    if not curso:
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND, detail='Curso não encontrado'
        )

    return curso


@router.put('/{curso_id}', response_model=CursoPublic)
def update_curso(
    curso_id: UUID,
    curso: CursoCreate,
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[CurrentUser, Depends(exigir_admin)],
):
    db_curso = session.scalar(select(Curso).where(Curso.id == curso_id))

    if not db_curso:
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND, detail='Curso não encontrado'
        )

    if curso.codigo is not None:
        db_curso.codigo = curso.codigo
    db_curso.nome = curso.nome
    db_curso.tipo_formacao = curso.tipo_formacao
    db_curso.modalidade = curso.modalidade
    db_curso.nivel_academico = curso.nivel_academico
    db_curso.carga_horaria_total = curso.carga_horaria_total
    db_curso.campus = curso.campus
    db_curso.duracao = curso.duracao
    db_curso.documentacao = curso.documentacao
    db_curso.ativo = curso.ativo
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT, detail='Código já cadastrado'
        )
    else:
        session.refresh(db_curso)
        return db_curso


@router.patch('/{curso_id}', response_model=CursoPublic)
def patch_curso(
    curso_id: UUID,
    curso: CursoUpdate,
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[CurrentUser, Depends(exigir_admin)],
):
    db_curso = session.scalar(select(Curso).where(Curso.id == curso_id))

    if not db_curso:
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND, detail='Curso não encontrado'
        )

    atualizacoes = curso.model_dump(exclude_unset=True)
    for campo, valor in atualizacoes.items():
        setattr(db_curso, campo, valor)

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT, detail='Código já cadastrado'
        )
    else:
        session.refresh(db_curso)
        return db_curso


@router.delete('/{curso_id}', response_model=Mensagem)
def delete_curso(
    curso_id: UUID,
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[CurrentUser, Depends(exigir_admin)],
):
    db_curso = session.scalar(select(Curso).where(Curso.id == curso_id))

    if not db_curso:
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND, detail='Curso não encontrado'
        )

    session.delete(db_curso)
    session.commit()

    return {'mensagem': 'Curso deletado'}
