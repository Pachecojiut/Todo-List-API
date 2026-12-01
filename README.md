# Todo List API

Uma API de tarefas feita com FastAPI e MySQL. Cada usuário vê apenas as próprias tarefas. O projeto é focado em autenticação, modelagem de banco de dados, design de API REST e segurança.

---

![Documentação Interativa da API](docs/imagens/swagger-overview.png)

---

# Índice

- [Funcionalidades](#funcionalidades)
- [Tecnologias](#tecnologias)
- [Como usar com Docker](#como-usar-com-docker)
- [Testes](#testes)
- [Endpoints](#endpoints)
- [Exemplos](#exemplos)
- [Códigos de resposta](#códigos-de-resposta)
- [Segurança](#segurança)
- [Decisões técnicas](#decisões-técnicas)
- [Estrutura](#estrutura-do-projeto)
- [Autor](#autor)
# Funcionalidades

- Cadastro e login de usuários, com retorno de token JWT
- CRUD completo de tarefas
- Rotas de tarefas protegidas: só usuários autenticados acessam
- Autorização: só o dono da tarefa pode editá-la ou apagá-la
- Paginação, filtro por status e ordenação na listagem
- Validação de dados e tratamento de erros


# Tecnologias

- Docker
- pytest 
- Python
- FastAPI
- MySQL (SQL puro, sem ORM)
- JWT (PyJWT) para autenticação
- bcrypt para hash de senhas
- Pydantic para validação de dados

# Como usar com Docker
Pré-requisito: Docker Desktop instalado e em execução.

1. Crie o arquivo `.env` na raiz do projeto, copiando o `.env.example`:

```powershell
Copy-Item .env.example .env
```

2. No `.env`, defina `DB_NAME`, `DB_PASSWORD` e `SECRET_KEY`. A chave secreta deve ter pelo menos 32 caracteres. Gere uma chave segura com:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

O Compose usa `DB_PASSWORD` e `DB_NAME` para configurar o MySQL e a conexão da API. Ele configura o endereço do banco como `db` dentro da rede Docker. Não compartilhe nem faça commit do `.env`.

3. Construa e inicie a API e o MySQL:

```powershell
docker compose up --build
```

A documentação interativa fica em <http://127.0.0.1:8000/docs>. Para parar os serviços, pressione `Ctrl+C` e execute:

```powershell
docker compose down
```

Os dados do MySQL ficam no volume Docker `mysql_data` e permanecem após `docker compose down`. Não use `docker compose down -v` se quiser preservar os dados. O script `database/schema.sql` é aplicado automaticamente quando o volume do banco é criado pela primeira vez.

# Testes
A suíte tem 52 testes que cobrem:

- cadastro e login (sucesso, e-mail repetido, senha errada, e-mail inexistente)
- criação e listagem de tarefas
- autorização por dono (403) e tarefa inexistente (404)
- tokens inválidos em todas as rotas protegidas (adulterado, assinatura errada, expirado, sem `sub`, `sub` inválido)

Pré-requisitos: Python 3.10 ou superior, um ambiente virtual e um MySQL local na porta 3306.

Os testes usam um banco separado chamado `todo_test`, para não mexer no banco usado pela API. Crie o banco e as tabelas no MySQL:

```sql
CREATE DATABASE IF NOT EXISTS todo_test;
USE todo_test;

CREATE TABLE users (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE todos (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    status ENUM('todo', 'in_progress', 'done') NOT NULL DEFAULT 'todo',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

No `.env`, coloque apenas os dados de conexão. O `conftest.py` já define o banco `todo_test` e uma chave JWT própria para os testes:
```
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=sua_senha_do_mysql
```

O `conftest.py` define automaticamente o banco de teste (`todo_test`) e a chave JWT dos testes. Antes de cada teste, a fixture confere que está conectada ao banco `todo_test` e limpa os dados de teste. Crie e ative um ambiente virtual, instale as dependências e rode os testes:

```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
python -m pytest
```

Para gerar o relatório de cobertura da aplicação:

```bash
python -m pytest --cov=app
```


# Endpoints

| Método | Rota | Descrição | Autenticação |
|---|---|---|---|
| POST | `/register` | Cria um usuário e devolve um token | Não |
| POST | `/login` | Autentica e devolve um token | Não |
| POST | `/todos` | Cria uma tarefa | Sim |
| GET | `/todos` | Lista as tarefas do usuário | Sim |
| PUT | `/todos/{id}` | Atualiza uma tarefa | Sim (só o dono) |
| DELETE | `/todos/{id}` | Apaga uma tarefa | Sim (só o dono) |

As rotas protegidas exigem o cabeçalho:

```
Authorization: Bearer <token>
```
**Usando o token nas rotas protegidas**

```
GET /todos
Authorization: Bearer SEU_TOKEN_JWT
```

### Exemplos

**Cadastro**

```json
POST /register
{
  "name": "John Doe",
  "email": "john@doe.com",
  "password": "password123"
}
```

Resposta:

```json
{ "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..." }
```



**Criar tarefa**

```json
POST /todos
{
  "title": "Buy groceries",
  "description": "Buy milk, eggs, and bread",
  "status": "todo"
}
```

Resposta:

```json
{
  "id": 1,
  "title": "Buy groceries",
  "description": "Buy milk, eggs, and bread",
  "status": "todo"
}
```

**Listar tarefas**

```
GET /todos?page=1&limit=10&status=done&sort_by=created_at&order=desc
```

| Parâmetro | Descrição | Valores | Padrão |
|---|---|---|---|
| `page` | página atual | inteiro ≥ 1 | 1 |
| `limit` | itens por página | de 1 a 100 | 10 |
| `status` | filtra por status | `todo`, `in_progress`, `done` | sem filtro |
| `sort_by` | campo de ordenação | `id`, `title`, `created_at` | `id` |
| `order` | direção | `asc`, `desc` | `asc` |

Resposta:

```json
{
  "data": [
    { "id": 1, "title": "Buy groceries", "description": "Buy milk, eggs, and bread", "status": "done" }
  ],
  "page": 1,
  "limit": 10,
  "total": 1
}
```

### Códigos de resposta

| Código | Quando acontece |
|---|---|
| 200 | sucesso (login, listagem, atualização) |
| 201 | recurso criado (cadastro, tarefa) |
| 204 | tarefa apagada |
| 401 | token ausente, inválido ou expirado; login incorreto |
| 403 | tentativa de alterar tarefa de outro usuário |
| 404 | tarefa não encontrada |
| 409 | e-mail já cadastrado |
| 422 | dados inválidos |


# Segurança

- As senhas são salvas com bcrypt, não em texto puro. O sistema também verifica o limite de tamanho aceito pelo bcrypt.
- Os tokens JWT expiram em 30 minutos. Tokens inválidos ou expirados recebem `401`.
- A chave JWT fica na variável `SECRET_KEY`. Ela precisa ter pelo menos 32 caracteres.
- As configurações do banco ficam no `.env`. Esse arquivo não deve ser enviado para o GitHub.
- As consultas usam parâmetros para evitar SQL injection. A ordenação só aceita os campos disponíveis na API.
- Cada usuário só pode ver e alterar suas próprias tarefas.
- Os dados enviados são validados. Por exemplo, e-mails precisam ter formato válido e o título da tarefa não pode ficar em branco.
- No login, a mensagem é a mesma para e-mail não cadastrado e senha incorreta.
---

![Tabela users com password_hash](docs/imagens/database-users.png)

---
# Decisões técnicas

- Usei SQL direto para praticar consultas no MySQL.
- Separei as rotas de usuários das rotas de tarefas.
- Usei JWT para proteger as rotas de tarefas.
- A listagem tem paginação, filtro por status e ordenação.
- O e-mail tem uma restrição `UNIQUE` no banco para evitar cadastros duplicados.

## Estrutura do projeto

```
Todo-List-API/
├── app/
│   ├── main.py            # criação da aplicação e registro das rotas
│   ├── database.py        # conexão com o MySQL
│   ├── schemas.py         # modelos de entrada e saída (Pydantic)
│   ├── security.py        # hash de senha e tokens JWT
│   ├── dependencies.py    # autenticação das rotas protegidas
│   └── routers/
│       ├── users.py       # cadastro e login
│       └── todos.py       # CRUD de tarefas
├── database/
│   └── schema.sql         # criação do banco e das tabelas
├── tests/
│   ├── conftest.py        # fixtures: client, user_factory, limpeza do banco
│   ├── test_auth.py       # cadastro e login
│   ├── test_todos.py      # CRUD, autorização e tokens inválidos
│   └── test_smoke.py      # a API sobe e a documentação abre
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .env.example
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
└── README.md
```


## Autor

Feito por [Pachecojiut](https://github.com/Pachecojiut).

[Linkedin](https://www.linkedin.com/in/davimacedopacheco/)
