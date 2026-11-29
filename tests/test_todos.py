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

@pytest.mark.parametrize('metodo, rota', [
    ('GET', '/todos'),
    ('POST', '/todos'),
    ('PUT', '/todos/1'),
    ('DELETE', '/todos/1')
])
def test_rotas_protegidas_sem_token(client, metodo, rota):
    resposta = client.request(metodo, rota)
    assert resposta.status_code == 401
