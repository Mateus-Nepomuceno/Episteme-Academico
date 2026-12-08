# Episteme — Serviço Acadêmico

Microsserviço responsável pela gestão de cursos, disciplinas, períodos de matrícula, solicitações de matrícula e visão acadêmica consolidada do aluno (resumo, pendências, notas recentes, compromissos, próximas aulas e histórico) no ecossistema **Episteme**.

## Stack

- **Python** `>= 3.12`
- **FastAPI** + **Pydantic / pydantic-settings**
- **SQLAlchemy** + **Alembic**
- **PostgreSQL** (`psycopg[binary]`) — compatível com SQLite em testes
- **PyJWT** + **HTTPX**
- **Poetry** (gerenciamento de dependências e ambiente virtual)
- **Pytest**, **Ruff** e **Typos** (testes e qualidade)

## Relações com outros serviços

- **Episteme-Identidade** (`:9000`): emite os tokens JWT validados aqui. Este serviço também encaminha `POST /auth/token` para permitir autenticação direta pelo Swagger (`/docs`).
- **Episteme-Turma** (`:9001`): fonte dos dados de alunos, ofertas de turma, horários, notas, frequência e atividades. As chamadas repassam o token do usuário autenticado.

## Pré-requisitos e instalação

- Python `>= 3.12`
- Poetry instalado
- Banco PostgreSQL acessível (ou SQLite para desenvolvimento rápido)

```bash
poetry install
```

## Variáveis de ambiente

Crie um arquivo `.env` na raiz do repositório (não versionado; já consta no `.gitignore`) com base em `academico/settings.py`:

| Variável | Obrigatória | Descrição |
|---|---|---|
| `DATABASE_URL` | Sim | String de conexão SQLAlchemy (ex.: `postgresql+psycopg://usuario:senha@localhost:5432/episteme`). |
| `DATABASE_SCHEMA` | Não | Schema opcional no PostgreSQL (padrão vazio). |
| `SECRET_KEY` | Sim | Chave de validação do JWT. Deve ser idêntica à do `Episteme-Identidade`. |
| `ALGORITHM` | Sim | Algoritmo JWT (ex.: `HS256`). |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Sim | Validade do token em minutos. |
| `TURMA_API_URL` | Sim | URL base do `Episteme-Turma` (ex.: `http://127.0.0.1:9001`). |
| `TURMA_TIMEOUT_SEGUNDOS` | Não | Timeout das requisições ao `Episteme-Turma` em segundos (padrão: `25.0`). |
| `IDENTIDADE_API_URL` | Não | URL base do `Episteme-Identidade` (ex.: `http://127.0.0.1:9000`; padrão no código: `http://127.0.0.1:8000`). |
| `CORS_ORIGINS` | Não | Origens permitidas separadas por vírgula (padrão: `http://localhost:5173`). |

## Migrações e carga inicial

As migrações Alembic ficam em `migrations/versions`.

```bash
# Aplicar migrações pendentes
poetry run alembic upgrade head

# Gerar nova migração após alterar modelos
poetry run alembic revision --autogenerate -m "descrição da mudança"

# Popular dados iniciais de desenvolvimento (opcional)
poetry run python -m academico.seed
```

## Execução local

Porta padrão do serviço no ecossistema Episteme: **`9002`**.

```bash
poetry run fastapi dev academico/app.py --port 9002
```

- Health check: `GET http://127.0.0.1:9002/`
- Documentação interativa (Swagger / OpenAPI): `http://127.0.0.1:9002/docs`

## Regras de período de matrícula

- O status de cada período (`agendado`, `aberto` ou `encerrado`) é calculado dinamicamente a partir das datas de início e fim.
- Um encerramento manual (`PATCH /periodos-matricula/{periodo_id}/encerrar`) é definitivo e não reabre o período.

## Módulos e rotas principais

Regras de acesso: **Público** (sem token), **Autenticado** (JWT válido) e **Admin** (`e_admin=true`).

| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| `GET` | `/` | Público | Verificação de disponibilidade (`{"mensagem": "OK"}`). |
| `POST` | `/auth/token` | Público | Encaminha autenticação para o `Episteme-Identidade` (uso no Swagger). |
| `GET` / `POST` | `/cursos/` | Público / Admin | Lista e cadastra cursos. |
| `GET` / `PUT` / `DELETE` | `/cursos/{curso_id}` | Público / Admin | Consulta, atualiza e remove curso. |
| `GET` / `POST` | `/disciplinas/` | Público / Admin | Lista e cadastra disciplinas. |
| `GET` / `PUT` / `DELETE` | `/disciplinas/{disciplina_id}` | Público / Admin | Consulta, atualiza e remove disciplina. |
| `POST` | `/matricula/solicitar` | Autenticado | Registra solicitação de matrícula e retorna protocolo único. |
| `GET` | `/matricula/solicitacoes` | Autenticado | Lista solicitações (aluno vê as próprias; admin vê todas). |
| `GET` | `/matricula/solicitacoes/{protocolo}` | Autenticado | Consulta solicitação por protocolo. |
| `PATCH` | `/matricula/solicitacoes/{protocolo}/observacao` | Admin | Atualiza observação administrativa da solicitação. |
| `GET` | `/matricula/turmas-disponiveis` | Autenticado | Consulta turmas ofertadas para matrícula no período aberto. |
| `GET` | `/matricula/situacao/{matricula_aluno}` | Autenticado | Consulta situação acadêmica do aluno. |
| `GET` / `POST` | `/periodos-matricula/` | Autenticado / Admin | Lista e cria períodos de matrícula. |
| `GET` | `/periodos-matricula/{periodo_id}` | Autenticado | Consulta detalhes de um período de matrícula. |
| `PATCH` | `/periodos-matricula/{periodo_id}/encerrar` | Admin | Encerra manualmente um período de matrícula. |
| `GET` | `/alunos/me/resumo` | Autenticado | Média geral, frequência geral e horas complementares do aluno. |
| `GET` | `/alunos/me/pendencias` | Autenticado | Atividades pendentes do aluno nas turmas matriculadas. |
| `GET` | `/alunos/me/notas/recentes` | Autenticado | Notas recentes lançadas para o aluno. |
| `GET` | `/alunos/me/compromissos` | Autenticado | Próximos prazos e avaliações do aluno. |
| `GET` | `/alunos/me/proximas-aulas` | Autenticado | Próximas aulas agendadas na semana. |
| `GET` | `/alunos/me/historico` | Autenticado | Histórico acadêmico de disciplinas encerradas. |

## Testes e qualidade

```bash
poetry run pytest
poetry run ruff check
```
