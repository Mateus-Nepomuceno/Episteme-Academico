from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from uuid import uuid4

from academico.app import app
from academico.models import Curso, EventoCalendario
from academico.security import CurrentUser, get_current_user


def test_create_curso_com_payload_minimo_do_admin(client):
    resp = client.post(
        '/cursos/',
        json={
            'nome': 'Engenharia de Software',
            'codigo': 'ESW',
            'carga_horaria_total': 3200,
            'duracao': 8,
            'ativo': True,
        },
    )
    assert resp.status_code == HTTPStatus.CREATED
    dados = resp.json()
    assert dados['nome'] == 'Engenharia de Software'
    assert dados['codigo'] == 'ESW'
    assert dados['carga_horaria_total'] == 3200
    assert dados['duracao'] == 8
    assert dados['ativo'] is True
    assert dados['tipo_formacao'] == 'Bacharelado'


def test_listar_cursos_com_busca_e_filtro_ativo(client, session):
    c1 = Curso(
        codigo='ESW',
        nome='Engenharia de Software',
        tipo_formacao='Bacharelado',
        modalidade='Presencial',
        nivel_academico='Graduação',
        carga_horaria_total=3200,
        campus='Campus Principal',
        ativo=True,
    )
    c2 = Curso(
        codigo='SI',
        nome='Sistemas de Informação',
        tipo_formacao='Bacharelado',
        modalidade='Presencial',
        nivel_academico='Graduação',
        carga_horaria_total=3000,
        campus='Campus Principal',
        ativo=False,
    )
    session.add_all([c1, c2])
    session.commit()

    resp_ativos = client.get('/cursos/', params={'ativo': True})
    assert [c['codigo'] for c in resp_ativos.json()['cursos']] == ['ESW']

    resp_inativos = client.get('/cursos/', params={'ativo': False})
    assert [c['codigo'] for c in resp_inativos.json()['cursos']] == ['SI']

    resp_busca = client.get('/cursos/', params={'busca': 'software'})
    assert [c['codigo'] for c in resp_busca.json()['cursos']] == ['ESW']


def test_patch_curso_edita_e_inativa(client, session):
    curso = Curso(
        codigo='CCOMP',
        nome='Ciência da Computação',
        tipo_formacao='Bacharelado',
        modalidade='Presencial',
        nivel_academico='Graduação',
        carga_horaria_total=3200,
        campus='Campus Principal',
        ativo=True,
    )
    session.add(curso)
    session.commit()

    resp = client.patch(
        f'/cursos/{curso.id}',
        json={'ativo': False, 'duracao': 8},
    )
    assert resp.status_code == HTTPStatus.OK
    dados = resp.json()
    assert dados['ativo'] is False
    assert dados['duracao'] == 8
    assert dados['nome'] == 'Ciência da Computação'

    app.dependency_overrides[get_current_user] = lambda: CurrentUser(
        id=uuid4(), email='aluno@teste.com', e_admin=False
    )
    negado = client.patch(f'/cursos/{curso.id}', json={'ativo': True})
    assert negado.status_code == HTTPStatus.FORBIDDEN
    app.dependency_overrides.clear()


def test_calendario_apenas_futuros_e_patch_evento(client, session):
    agora = datetime.now(timezone.utc)
    passado = EventoCalendario(
        titulo='Marco Passado',
        tipo='academico',
        data_inicio=agora - timedelta(days=10),
        data_fim=agora - timedelta(days=9),
        periodo_letivo='2026.2',
        publico=True,
    )
    futuro = EventoCalendario(
        titulo='Marco Futuro',
        tipo='academico',
        data_inicio=agora + timedelta(days=5),
        data_fim=agora + timedelta(days=6),
        periodo_letivo='2026.2',
        publico=True,
    )
    session.add_all([passado, futuro])
    session.commit()

    resp = client.get('/calendario/eventos', params={'apenas_futuros': True})
    assert resp.status_code == HTTPStatus.OK
    assert [e['titulo'] for e in resp.json()['eventos']] == ['Marco Futuro']

    resp_patch = client.patch(
        f'/calendario/eventos/{futuro.id}',
        json={'titulo': 'Marco Futuro Atualizado'},
    )
    assert resp_patch.status_code == HTTPStatus.OK
    assert resp_patch.json()['titulo'] == 'Marco Futuro Atualizado'


def test_create_curso_sem_codigo_gera_automaticamente(client):
    r1 = client.post(
        '/cursos/',
        json={
            'nome': 'Engenharia de Software',
            'carga_horaria_total': 3200,
            'duracao': 8,
            'ativo': True,
        },
    )
    assert r1.status_code == HTTPStatus.CREATED
    assert r1.json()['codigo'] == 'ES001'

    r2 = client.post(
        '/cursos/',
        json={
            'nome': 'Engenharia de Sistemas',
            'codigo': '   ',
            'carga_horaria_total': 3200,
        },
    )
    assert r2.status_code == HTTPStatus.CREATED
    assert r2.json()['codigo'] == 'ES002'
