from uuid import UUID, uuid4

from sqlalchemy.orm import Mapped, mapped_as_dataclass, mapped_column, registry

table_registry = registry()

from datetime import datetime

from sqlalchemy import JSON, DateTime, func


@mapped_as_dataclass(table_registry)
class Disciplina:
    __tablename__ = 'disciplinas'

    id: Mapped[UUID] = mapped_column(
        primary_key=True, default=uuid4, init=False
    )
    codigo: Mapped[str] = mapped_column(unique=True)
    nome: Mapped[str]
    carga_horaria: Mapped[int]
    tipo: Mapped[str]
    departamento: Mapped[str]
    creditos: Mapped[int | None] = mapped_column(default=None)
    periodo_curricular: Mapped[int | None] = mapped_column(default=None)
    ementa: Mapped[str | None] = mapped_column(default=None)
    bibliografia: Mapped[str | None] = mapped_column(default=None)
    pre_requisitos: Mapped[str | None] = mapped_column(default=None)


@mapped_as_dataclass(table_registry)
class Curso:
    __tablename__ = 'cursos'

    id: Mapped[UUID] = mapped_column(
        primary_key=True, default=uuid4, init=False
    )
    codigo: Mapped[str] = mapped_column(unique=True)
    nome: Mapped[str]
    tipo_formacao: Mapped[str]
    modalidade: Mapped[str]
    nivel_academico: Mapped[str]
    carga_horaria_total: Mapped[int]
    campus: Mapped[str]
    duracao: Mapped[int | None] = mapped_column(default=None)
    documentacao: Mapped[str | None] = mapped_column(default=None)
    ativo: Mapped[bool] = mapped_column(default=True)


@mapped_as_dataclass(table_registry)
class SolicitacaoMatricula:
    __tablename__ = 'solicitacoes_matricula'

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid4,
        init=False,
    )
    protocolo: Mapped[UUID] = mapped_column(
        unique=True,
        default=uuid4,
        init=False,
    )
    usuario_id: Mapped[UUID]
    aluno_id: Mapped[UUID]
    curso_id: Mapped[UUID]
    periodo_letivo: Mapped[str]
    observacao: Mapped[str | None] = mapped_column(default=None)
    turmas_ids: Mapped[list[str]] = mapped_column(
        JSON,
        default_factory=list,
        server_default='[]',
    )
    situacao: Mapped[str] = mapped_column(default='pendente')
    data_solicitacao: Mapped[datetime] = mapped_column(
        init=False,
        server_default=func.now(),
    )


@mapped_as_dataclass(table_registry)
class PeriodoMatricula:
    __tablename__ = "periodos_matricula"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid4,
        init=False,
    )

    periodo_letivo: Mapped[str]

    data_inicial: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
    )

    data_final: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
    )

    cursos_ids: Mapped[list[str]] = mapped_column(JSON)

    tipo: Mapped[str]

    turmas_ids: Mapped[list[str]] = mapped_column(
        JSON,
        default_factory=list,
        server_default="[]",
    )

    status: Mapped[str] = mapped_column(
        default="agendado",
    )


@mapped_as_dataclass(table_registry)
class AtividadeComplementar:
    __tablename__ = 'atividades_complementares'

    id: Mapped[UUID] = mapped_column(
        primary_key=True, default=uuid4, init=False
    )
    aluno_id: Mapped[UUID]
    descricao: Mapped[str]
    horas: Mapped[int]
    situacao: Mapped[str] = mapped_column(default='pendente')


@mapped_as_dataclass(table_registry)
class SolicitacaoDocumento:
    __tablename__ = 'solicitacoes_documentos'

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid4,
        init=False,
    )
    protocolo: Mapped[UUID] = mapped_column(
        unique=True,
        default=uuid4,
        init=False,
    )
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    aluno_id: Mapped[UUID] = mapped_column(index=True)
    tipo_documento: Mapped[str]
    status: Mapped[str] = mapped_column(default='PENDENTE')
    observacao: Mapped[str | None] = mapped_column(default=None)
    arquivo_nome: Mapped[str | None] = mapped_column(default=None)
    arquivo_caminho: Mapped[str | None] = mapped_column(default=None)
    arquivo_mime: Mapped[str | None] = mapped_column(default=None)
    historico: Mapped[list[dict]] = mapped_column(
        JSON,
        default_factory=list,
        server_default='[]',
    )
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        init=False,
        server_default=func.now(),
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        init=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


@mapped_as_dataclass(table_registry)
class EventoCalendario:
    __tablename__ = 'eventos_calendario'

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid4,
        init=False,
    )
    titulo: Mapped[str]
    tipo: Mapped[str]
    data_inicio: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    data_fim: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    periodo_letivo: Mapped[str] = mapped_column(index=True)
    descricao: Mapped[str | None] = mapped_column(default=None)
    curso_id: Mapped[UUID | None] = mapped_column(default=None, index=True)
    publico: Mapped[bool] = mapped_column(default=True)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        init=False,
        server_default=func.now(),
    )
