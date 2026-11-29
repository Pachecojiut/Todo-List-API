import pytest

def test_criar_tarefa_retorna_201_e_aparece_na_listagem(client, auth_headers):
    dados_enviados = {
        'title': 'Estudar',
        'description': 'Linguagem GO',
        'status': 'todo',
    }

    resposta = client.post('/todos', json=dados_enviados, headers=auth_headers)
    assert resposta.status_code == 201
    criada = resposta.json()
    assert isinstance(criada['id'], int)
    assert criada['title'] == dados_enviados['title']
    assert criada['description'] == dados_enviados['description']
    assert criada['status'] == dados_enviados['status']

    resposta_lista = client.get('/todos', headers=auth_headers)
    assert resposta_lista.status_code == 200
    listagem = resposta_lista.json()
    assert listagem['total'] == 1
    assert len(listagem['data']) == 1
    assert listagem['data'][0] == criada

#* Teste de criar tarefa sem token

def test_criar_tarefa_sem_token(client):
    resposta = client.post('/todos', json={
        'title': 'Estudar Python'
    })
    assert resposta.status_code == 401

#* Fixture que protege as rotas com 401

@pytest.mark.parametrize('metodo, rota', [
    ('GET', '/todos'),
    ('POST', '/todos'),
    ('PUT', '/todos/1'),
    ('DELETE', '/todos/1')
])
def test_rotas_protegidas_sem_token(client, metodo, rota):
    resposta = client.request(metodo, rota)
    assert resposta.status_code == 401

#* Dois usuarios criados pela fixture 'user_factory'

def test_isolamento_entre_usuarios(client, user_factory):
    #*ARRANGE: Criar os usuarios
    headers_a = user_factory(
        'usuario_a@email.com',
        'Usuario A'
    )
    headers_b = user_factory(
        'usuario_b@gmail.com',
        'Usuario B'
    )
    #?ACT:Usuario A cria tarefa
    tarefa_a = client.post('/todos', json={
        'title': 'Tarefa do Usuario A'
    }, headers=headers_a)
    assert tarefa_a.status_code == 201

    #?ASSERT A:Usuario A enxerga sua tarefa
    tarefa_a = client.get('/todos', headers=headers_a)
    dados_a = tarefa_a.json()
    assert tarefa_a.status_code == 200
    assert dados_a['total'] == 1

    #?ASSERT B:Usuario B nao enxerga a tarefa do usuario A
    tarefa_b = client.get('/todos', headers=headers_b)
    dados_b = tarefa_b.json()
    assert tarefa_b.status_code == 200
    assert dados_b['total'] == 0
    assert dados_b['data'] == []

def test_autorizacao_por_dono(client, user_factory):
    headers_a = user_factory(
    'usuario_a@email.com',
    'Usuário A'
)
    headers_b = user_factory(
        'usuario_b@email.com',
        'Usuário B'
    )

    #? Usuario A cria tarefa
    tarefa_a = client.post('/todos', json={
        'title': 'Tarefa importante'
    }, headers=headers_a)
    assert tarefa_a.status_code == 201
    tarefa_id = tarefa_a.json()['id']

    #? Usuario B tenta editar a tarefa de A
    resposta_put = client.put(f'/todos/{tarefa_id}', json={
        'title': 'tarefa alterada por B'
    }, headers=headers_b)
    assert resposta_put.status_code == 403

    #? Usuario B tenta excluir a tarefa de A
    resposta_delete = client.delete(f'/todos/{tarefa_id}', headers=headers_b)
    assert resposta_delete.status_code == 403

    #? Usuario A ve se a sua tarefa continua intacta
    resposta_a = client.get('/todos', headers=headers_a)
    dados_a = resposta_a.json()
    assert resposta_a.status_code == 200
    assert dados_a['total'] == 1
    assert dados_a['data'][0]['id'] == tarefa_id
    assert dados_a['data'][0]['title'] == 'Tarefa importante'

def test_tarefa_inexistente(client, auth_headers):
    resposta_put = client.put('/todos/99999', json={
        'title': 'Tarefa inexistente'
    }, headers=auth_headers)
    assert resposta_put.status_code == 404

    resposta_delete = client.delete('/todos/99999', headers=auth_headers)
    assert resposta_delete.status_code == 404
