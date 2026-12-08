from datetime import datetime, timezone
from http import HTTPStatus
from uuid import uuid4

from academico.app import app
from academico.security import CurrentUser, get_current_user


def _mock_user(e_admin=False):
    user = CurrentUser(
        id=uuid4(),
        email='user@episteme.edu.br',
        e_admin=e_admin,
        token='fake-token',
    )
    app.dependency_overrides[get_current_user] = lambda: user
    return user


def test_crud_e_listagem_eventos_calendario(client):
    _mock_user(e_admin=True)
    inicio = datetime(2026, 3, 2, 8, 0, tzinfo=timezone.utc).isoformat()
    fim = datetime(2026, 3, 2, 18, 0, tzinfo=timezone.utc).isoformat()

    resp = client.post(
        '/calendario/eventos',
        json={
            'titulo': 'Início do Semestre 2026.1',
            'tipo': 'ACADEMICO',
            'data_inicio': inicio,
            'data_fim': fim,
            'periodo_letivo': '2026.1',
            'descricao': 'Abertura oficial das aulas',
            'publico': True,
        },
    )
    assert resp.status_code == HTTPStatus.CREATED
    evento_id = resp.json()['id']

    # Evento privado (não aparece para usuário comum)
    resp_priv = client.post(
        '/calendario/eventos',
        json={
            'titulo': 'Reunião Interna Coordenação',
            'tipo': 'ADMINISTRATIVO',
            'data_inicio': inicio,
            'data_fim': fim,
            'periodo_letivo': '2026.1',
            'publico': False,
        },
    )
    assert resp_priv.status_code == HTTPStatus.CREATED

    # Admin vê os 2
    lista_admin = client.get('/calendario/eventos?periodo_letivo=2026.1')
    assert lista_admin.status_code == HTTPStatus.OK
    assert len(lista_admin.json()['eventos']) == 2

    # Usuário comum vê apenas o público e não pode criar
    _mock_user(e_admin=False)
    lista_comum = client.get('/calendario/eventos?periodo_letivo=2026.1')
    assert lista_comum.status_code == HTTPStatus.OK
    assert len(lista_comum.json()['eventos']) == 1
    assert lista_comum.json()['eventos'][0]['id'] == evento_id

    resp_forbidden = client.post(
        '/calendario/eventos',
        json={
            'titulo': 'Tentativa',
            'tipo': 'ACADEMICO',
            'data_inicio': inicio,
            'data_fim': fim,
            'periodo_letivo': '2026.1',
        },
    )
    assert resp_forbidden.status_code == HTTPStatus.FORBIDDEN

    # Admin atualiza e deleta
    _mock_user(e_admin=True)
    resp_upd = client.put(
        f'/calendario/eventos/{evento_id}',
        json={'titulo': 'Início Oficial 2026.1'},
    )
    assert resp_upd.status_code == HTTPStatus.OK
    assert resp_upd.json()['titulo'] == 'Início Oficial 2026.1'

    resp_del = client.delete(f'/calendario/eventos/{evento_id}')
    assert resp_del.status_code == HTTPStatus.OK

    app.dependency_overrides.clear()
