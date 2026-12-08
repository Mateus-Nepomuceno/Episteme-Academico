from http import HTTPStatus
from uuid import uuid4

from academico.app import app
from academico.models import SolicitacaoDocumento
from academico.security import CurrentUser, get_current_user


def _mock_user(uid=None, e_admin=False):
    user = CurrentUser(
        id=uid or uuid4(),
        email='aluno@episteme.edu.br',
        e_admin=e_admin,
        token='fake-token',
    )
    app.dependency_overrides[get_current_user] = lambda: user
    return user


def test_listar_catalogo_documentos(client):
    _mock_user()
    resp = client.get('/documentos/catalogo')
    app.dependency_overrides.clear()

    assert resp.status_code == HTTPStatus.OK
    codigos = {d['codigo'] for d in resp.json()['documentos']}
    assert {
        'DECLARACAO_MATRICULA',
        'HISTORICO_ESCOLAR',
        'ATESTADO_FREQUENCIA',
        'DECLARACAO_VINCULO',
    }.issubset(codigos)


def test_criar_e_listar_solicitacao_documento(client, monkeypatch):
    user = _mock_user()
    aluno_id = uuid4()
    monkeypatch.setattr(
        'academico.routers.documentos.buscar_aluno_por_usuario',
        lambda uid, token: {'id': str(aluno_id), 'usuario_id': str(uid)},
    )

    resp = client.post(
        '/documentos/solicitacoes',
        json={
            'tipo_documento': 'DECLARACAO_MATRICULA',
            'observacao': 'Para estágio',
        },
    )
    assert resp.status_code == HTTPStatus.CREATED
    body = resp.json()
    assert body['tipo_documento'] == 'DECLARACAO_MATRICULA'
    assert body['status'] == 'PENDENTE'
    assert body['protocolo']
    assert len(body['historico']) == 1

    lista = client.get('/documentos/solicitacoes')
    assert lista.status_code == HTTPStatus.OK
    assert len(lista.json()['solicitacoes']) == 1

    detalhe = client.get(f"/documentos/solicitacoes/{body['protocolo']}")
    assert detalhe.status_code == HTTPStatus.OK
    assert detalhe.json()['protocolo'] == body['protocolo']

    # Outro usuário não enxerga
    _mock_user(uid=uuid4(), e_admin=False)
    negado = client.get(f"/documentos/solicitacoes/{body['protocolo']}")
    assert negado.status_code == HTTPStatus.NOT_FOUND

    app.dependency_overrides.clear()


def test_criar_solicitacao_documento_tipo_invalido(client):
    _mock_user()
    resp = client.post(
        '/documentos/solicitacoes',
        json={'tipo_documento': 'TIPO_INEXISTENTE'},
    )
    app.dependency_overrides.clear()

    assert resp.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_download_documento_pendente_e_disponivel(client, session):
    user = _mock_user()
    sol = SolicitacaoDocumento(
        usuario_id=user.id,
        aluno_id=uuid4(),
        tipo_documento='HISTORICO_ESCOLAR',
        status='PENDENTE',
    )
    session.add(sol)
    session.commit()
    session.refresh(sol)

    resp_pendente = client.get(
        f'/documentos/solicitacoes/{sol.protocolo}/arquivo'
    )
    assert resp_pendente.status_code == HTTPStatus.CONFLICT

    sol.status = 'DISPONIVEL'
    session.commit()

    resp_ok = client.get(f'/documentos/solicitacoes/{sol.protocolo}/arquivo')
    assert resp_ok.status_code == HTTPStatus.OK
    assert str(sol.protocolo) in resp_ok.text
    assert 'attachment' in resp_ok.headers.get('content-disposition', '')

    app.dependency_overrides.clear()
