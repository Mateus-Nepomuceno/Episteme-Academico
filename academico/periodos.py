from datetime import datetime, timezone

from sqlalchemy.orm import Session

from academico.models import PeriodoMatricula


def _utc_naive(dt: datetime) -> datetime:
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def calcular_status(
    periodo: PeriodoMatricula,
    agora: datetime | None = None,
) -> str:
    if periodo.status == "encerrado":
        return "encerrado"

    if agora is None:
        agora = datetime.now(timezone.utc).replace(tzinfo=None)
    else:
        agora = _utc_naive(agora)

    data_inicial = _utc_naive(periodo.data_inicial)
    data_final = _utc_naive(periodo.data_final)

    if agora >= data_final:
        return "encerrado"

    if agora >= data_inicial:
        return "aberto"

    return "agendado"


def atualizar_status(
    periodo: PeriodoMatricula,
    session: Session,
) -> PeriodoMatricula:
    novo_status = calcular_status(periodo)

    if periodo.status != novo_status:
        periodo.status = novo_status
        session.commit()
        session.refresh(periodo)

    return periodo
