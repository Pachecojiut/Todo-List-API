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