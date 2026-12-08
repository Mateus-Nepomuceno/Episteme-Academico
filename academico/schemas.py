from datetime import date, datetime, time, timezone
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PlainSerializer,
    field_validator,
    model_validator,
)

MENSAGEM_FUSO_HORARIO = (
    "A data deve incluir o fuso horário, como -03:00 ou +00:00"
)
MENSAGEM_INTERVALO_INVALIDO = "A data final deve ser posterior à data inicial"


def _em_utc(valor: datetime) -> datetime:
    if valor.tzinfo is None:
        return valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(timezone.utc)


class Mensagem(BaseModel):
    mensagem: str


class FiltroPaginacao(BaseModel):
    offset: int = Field(0, ge=0)
    limit: int = Field(100, ge=1)


class DisciplinaCreate(BaseModel):
    codigo: str
    nome: str
    carga_horaria: int
    tipo: str
    departamento: str
    creditos: int | None = None
    periodo_curricular: int | None = None
    ementa: str | None = None
    bibliografia: str | None = None
    pre_requisitos: str | None = None


class DisciplinaPublic(BaseModel):
    id: UUID
    codigo: str
    nome: str
    carga_horaria: int
    tipo: str
    departamento: str
    creditos: int | None
    periodo_curricular: int | None
    ementa: str | None
    bibliografia: str | None
    pre_requisitos: str | None
    model_config = ConfigDict(from_attributes=True)


class DisciplinaList(BaseModel):
    disciplinas: list[DisciplinaPublic]


class CursoCreate(BaseModel):
    codigo: str | None = None
    nome: str = Field(min_length=1)
    tipo_formacao: str = 'Bacharelado'
    modalidade: str = 'Presencial'
    nivel_academico: str = 'Graduação'
    carga_horaria_total: int = Field(default=0, ge=0)
    campus: str = 'Campus Principal'
    duracao: int | None = Field(default=None, ge=1)
    documentacao: str | None = None
    ativo: bool = True

    @field_validator('codigo', mode='before')
    @classmethod
    def normalizar_codigo(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        if isinstance(valor, str):
            limpo = valor.strip()
            return limpo or None
        return valor


class CursoUpdate(BaseModel):
    codigo: str | None = Field(default=None, min_length=1)
    nome: str | None = Field(default=None, min_length=1)
    tipo_formacao: str | None = None
    modalidade: str | None = None
    nivel_academico: str | None = None
    carga_horaria_total: int | None = Field(default=None, ge=0)
    campus: str | None = None
    duracao: int | None = Field(default=None, ge=1)
    documentacao: str | None = None
    ativo: bool | None = None


class CursoPublic(BaseModel):
    id: UUID
    codigo: str
    nome: str
    tipo_formacao: str
    modalidade: str
    nivel_academico: str
    carga_horaria_total: int
    campus: str
    duracao: int | None
    documentacao: str | None
    ativo: bool
    model_config = ConfigDict(from_attributes=True)


class CursoList(BaseModel):
    cursos: list[CursoPublic]


class SolicitacaoMatriculaCreate(BaseModel):
    periodo_letivo: str = Field(pattern=r'^\d{4}\.[12]$')
    turmas_ids: list[UUID] = Field(min_length=1)


class SolicitacaoMatriculaUpdate(BaseModel):
    turmas_ids: list[UUID] = Field(min_length=1)


class SolicitacaoMatriculaResponse(BaseModel):
    id: UUID
    protocolo: UUID
    usuario_id: UUID
    aluno_id: UUID
    curso_id: UUID
    periodo_letivo: str
    turmas_ids: list[UUID]
    situacao: str
    data_solicitacao: datetime
    observacao: str | None = None

    model_config = ConfigDict(from_attributes=True)


class SolicitacaoMatriculaCriadaResponse(SolicitacaoMatriculaResponse):
    mensagem: str


class SolicitacoesMatriculaList(BaseModel):
    solicitacoes: list[SolicitacaoMatriculaResponse]


class ObservacaoMatriculaUpdate(BaseModel):
    observacao: str | None = Field(default=None, max_length=1000)


class PeriodoMatriculaCreate(BaseModel):
    periodo_letivo: str = Field(
        pattern=r"^\d{4}\.[12]$",
    )
    data_inicial: datetime
    data_final: datetime
    cursos_ids: list[UUID] = Field(min_length=1)
    tipo: Literal["regular", "ajuste", "extraordinario"]
    turmas_ids: list[UUID] = Field(default_factory=list)

    @field_validator("data_inicial", "data_final")
    @classmethod
    def normalizar_data(cls, valor: datetime) -> datetime:
        if valor.tzinfo is None or valor.utcoffset() is None:
            raise ValueError(MENSAGEM_FUSO_HORARIO)

        return valor.astimezone(timezone.utc).replace(tzinfo=None)

    @model_validator(mode="after")
    def validar_intervalo(self):
        if self.data_final <= self.data_inicial:
            raise ValueError(MENSAGEM_INTERVALO_INVALIDO)
        return self


class PeriodoMatriculaResponse(BaseModel):
    id: UUID
    periodo_letivo: str
    data_inicial: Annotated[datetime, PlainSerializer(_em_utc)]
    data_final: Annotated[datetime, PlainSerializer(_em_utc)]
    cursos_ids: list[UUID]
    tipo: Literal["regular", "ajuste", "extraordinario"]
    turmas_ids: list[UUID]
    status: Literal["agendado", "aberto", "encerrado"]

    model_config = ConfigDict(from_attributes=True)


class PeriodoMatriculaCriadoResponse(PeriodoMatriculaResponse):
    mensagem: str


class PeriodosMatriculaList(BaseModel):
    periodos: list[PeriodoMatriculaResponse]


DiaSemanaFiltro = Literal["Segunda", "Terça", "Quarta", "Quinta", "Sexta"]


class HorarioTurmaResponse(BaseModel):
    dia_semana: DiaSemanaFiltro
    horario_inicio: time
    horario_fim: time
    local: str


class ProfessorTurmaResponse(BaseModel):
    id: UUID
    matricula_id: str
    nome: str | None = None


class TurmaMatriculadaResponse(BaseModel):
    id: UUID
    nome: str
    codigo: str | None = None
    periodo_letivo: str | None = None
    professor: ProfessorTurmaResponse | None = None
    horarios: list[HorarioTurmaResponse] = Field(default_factory=list)
    media: float | None = None
    frequencia: int | None = None
    progresso: int | None = None
    nota_final: float | None = None
    frequencia_final: int | None = None
    situacao: str | None = None


class DisciplinaMatriculadaResponse(DisciplinaPublic):
    turmas: list[TurmaMatriculadaResponse]


class MinhasDisciplinasResponse(BaseModel):
    disciplinas: list[DisciplinaMatriculadaResponse]


class TurmaDisponivelResponse(BaseModel):
    id: UUID
    nome: str
    codigo: str | None = None
    disciplina: str
    periodo_letivo: str
    capacidade: int | None = None
    vagas_disponiveis: int | None = None
    professor: ProfessorTurmaResponse | None = None
    professor_matricula_id: str | None = None
    horarios: list[HorarioTurmaResponse] = Field(default_factory=list)


class TurmasDisponiveisResponse(BaseModel):
    periodo_letivo: str
    turmas: list[TurmaDisponivelResponse]


class SituacaoAcademicaAlunoPublic(BaseModel):
    aluno_usuario_id: UUID
    matricula: str
    curso: CursoPublic
    ativo: bool


class ResumoAluno(BaseModel):
    media_geral: float | None
    frequencia_geral: int | None
    horas_complementares: int


class PendenciaAluno(BaseModel):
    id: UUID
    titulo: str
    disciplina: str
    turma_id: UUID
    tipo: str
    prazo: datetime
    situacao: str


class PendenciasAluno(BaseModel):
    pendencias: list[PendenciaAluno]


class NotaRecenteAluno(BaseModel):
    avaliacao_id: UUID
    nome: str
    disciplina: str
    turma_id: UUID
    data: date
    valor: float


class NotasRecentesAluno(BaseModel):
    notas: list[NotaRecenteAluno]


class CompromissoAluno(BaseModel):
    id: UUID
    titulo: str
    tipo: str
    data: datetime
    disciplina: str
    turma_id: UUID


class CompromissosAluno(BaseModel):
    compromissos: list[CompromissoAluno]


class ProximaAulaAluno(BaseModel):
    turma_id: UUID
    disciplina: str
    data: datetime
    horario_fim: time
    local: str


class ProximasAulasAluno(BaseModel):
    aulas: list[ProximaAulaAluno]


class ItemHistoricoAluno(BaseModel):
    turma_id: UUID
    disciplina: str
    periodo_letivo: str | None
    nota_final: float | None
    frequencia_final: int | None
    situacao: str


class HistoricoAluno(BaseModel):
    disciplinas: list[ItemHistoricoAluno]


class ItemCatalogoDocumento(BaseModel):
    codigo: str
    nome: str
    descricao: str
    prazo_estimado: str


class CatalogoDocumentosResponse(BaseModel):
    documentos: list[ItemCatalogoDocumento]


class SolicitacaoDocumentoCreate(BaseModel):
    tipo_documento: str
    observacao: str | None = Field(default=None, max_length=500)


class SolicitacaoDocumentoResponse(BaseModel):
    id: UUID
    protocolo: UUID
    usuario_id: UUID
    aluno_id: UUID
    tipo_documento: str
    status: str
    observacao: str | None
    arquivo_nome: str | None = None
    historico: list[dict] = Field(default_factory=list)
    criado_em: datetime
    atualizado_em: datetime

    model_config = ConfigDict(from_attributes=True)


class SolicitacoesDocumentoList(BaseModel):
    solicitacoes: list[SolicitacaoDocumentoResponse]


class EventoCalendarioCreate(BaseModel):
    titulo: str = Field(min_length=1, max_length=200)
    tipo: str = Field(min_length=1, max_length=60)
    data_inicio: datetime
    data_fim: datetime
    periodo_letivo: str = Field(min_length=1, max_length=20)
    descricao: str | None = Field(default=None, max_length=1000)
    curso_id: UUID | None = None
    publico: bool = True


class EventoCalendarioUpdate(BaseModel):
    titulo: str | None = Field(default=None, min_length=1, max_length=200)
    tipo: str | None = Field(default=None, min_length=1, max_length=60)
    data_inicio: datetime | None = None
    data_fim: datetime | None = None
    periodo_letivo: str | None = Field(default=None, min_length=1, max_length=20)
    descricao: str | None = Field(default=None, max_length=1000)
    curso_id: UUID | None = None
    publico: bool | None = None


class EventoCalendarioResponse(BaseModel):
    id: UUID
    titulo: str
    tipo: str
    data_inicio: datetime
    data_fim: datetime
    periodo_letivo: str
    descricao: str | None
    curso_id: UUID | None
    publico: bool
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)


class EventosCalendarioList(BaseModel):
    eventos: list[EventoCalendarioResponse]
