import pytest
import jwt
import os
import time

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


@pytest.mark.parametrize('dados', [
    {'title': '   '},
    {'title': 'Título válido', 'description': 'x' * 5001},
])
def test_criar_tarefa_retorna_422_com_dados_invalidos(client, auth_headers, dados):
    resposta = client.post('/todos', json=dados, headers=auth_headers)
    assert resposta.status_code == 422


def test_listar_tarefas_retorna_pagina_filtrada_e_ordenada(client, auth_headers):
    tarefas = [
        {'title': 'Zebra', 'status': 'todo'},
        {'title': 'Abacate', 'status': 'done'},
        {'title': 'Banana', 'status': 'todo'},
    ]
    for dados in tarefas:
        resposta = client.post('/todos', json=dados, headers=auth_headers)
        assert resposta.status_code == 201

    resposta_pagina = client.get(
        '/todos?page=2&limit=1&sort_by=title&order=asc',
        headers=auth_headers
    )
    assert resposta_pagina.status_code == 200
    dados_pagina = resposta_pagina.json()
    assert dados_pagina['page'] == 2
    assert dados_pagina['limit'] == 1
    assert dados_pagina['total'] == 3
    assert [tarefa['title'] for tarefa in dados_pagina['data']] == ['Banana']

    resposta_desc = client.get(
        '/todos?sort_by=title&order=desc&limit=1',
        headers=auth_headers
    )
    assert resposta_desc.status_code == 200
    assert [tarefa['title'] for tarefa in resposta_desc.json()['data']] == ['Zebra']

    resposta_filtro = client.get('/todos?status=done', headers=auth_headers)
    assert resposta_filtro.status_code == 200
    dados_filtro = resposta_filtro.json()
    assert dados_filtro['total'] == 1
    assert [tarefa['title'] for tarefa in dados_filtro['data']] == ['Abacate']


@pytest.mark.parametrize('parametros', [
    'page=0',
    'limit=0',
    'limit=101',
    'status=invalid',
    'sort_by=invalid',
    'order=invalid',
])
def test_listar_tarefas_retorna_422_com_parametro_invalido(
    client, auth_headers, parametros
):
    resposta = client.get(f'/todos?{parametros}', headers=auth_headers)
    assert resposta.status_code == 422


def test_atualizar_tarefa_retorna_dados_novos_na_listagem(client, auth_headers):
    resposta_criacao = client.post('/todos', json={'title': 'Original'}, headers=auth_headers)
    tarefa_id = resposta_criacao.json()['id']
    novos_dados = {
        'title': 'Atualizada',
        'description': 'Descrição atualizada',
        'status': 'done',
    }

    resposta_put = client.put(f'/todos/{tarefa_id}', json=novos_dados, headers=auth_headers)
    assert resposta_put.status_code == 200
    assert resposta_put.json() == {'id': tarefa_id, **novos_dados}

    resposta_lista = client.get('/todos', headers=auth_headers)
    assert resposta_lista.json()['data'] == [resposta_put.json()]


def test_excluir_tarefa_remove_item_da_listagem(client, auth_headers):
    resposta_criacao = client.post('/todos', json={'title': 'Remover'}, headers=auth_headers)
    tarefa_id = resposta_criacao.json()['id']

    resposta_delete = client.delete(f'/todos/{tarefa_id}', headers=auth_headers)
    assert resposta_delete.status_code == 204

    resposta_lista = client.get('/todos', headers=auth_headers)
    assert resposta_lista.status_code == 200
    assert resposta_lista.json()['total'] == 0
    assert resposta_lista.json()['data'] == []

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
        'usuario.a@example.com',
        'Usuário A'
    )
    headers_b = user_factory(
        'usuario.b@example.com',
        'Usuário B'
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

@pytest.mark.parametrize('metodo', ['PUT', 'DELETE'])
def test_autorizacao_por_dono(client, user_factory, metodo):
    headers_a = user_factory(
        'usuario.a@example.com',
        'Usuário A'
    )
    headers_b = user_factory(
        'usuario.b@example.com',
        'Usuário B'
    )

    #? Usuario A cria tarefa
    resposta_criacao = client.post('/todos', json={
        'title': 'Tarefa importante'
    }, headers=headers_a)
    assert resposta_criacao.status_code == 201
    tarefa_criada = resposta_criacao.json()
    tarefa_id = tarefa_criada['id']

    # Usuario B tenta alterar ou excluir a tarefa de A.
    resposta = client.request(
        metodo,
        f'/todos/{tarefa_id}',
        json={'title': 'Tarefa alterada por B'} if metodo == 'PUT' else None,
        headers=headers_b
    )
    assert resposta.status_code == 403

    #? Usuario A ve se a sua tarefa continua intacta
    resposta_a = client.get('/todos', headers=headers_a)
    dados_a = resposta_a.json()
    assert resposta_a.status_code == 200
    assert dados_a['total'] == 1
    assert dados_a['data'][0] == tarefa_criada

def test_tarefa_inexistente(client, auth_headers):
    resposta_put = client.put('/todos/99999', json={
        'title': 'Tarefa inexistente'
    }, headers=auth_headers)
    assert resposta_put.status_code == 404

    resposta_delete = client.delete('/todos/99999', headers=auth_headers)
    assert resposta_delete.status_code == 404


@pytest.mark.parametrize('tipo_token', [
    'adulterado',
    'assinatura_errada',
    'expirado',
    'sem_sub',
    'sub_invalido'
])
@pytest.mark.parametrize('metodo, rota', [
    ('GET', '/todos'),
    ('POST', '/todos'),
    ('PUT', '/todos/1'),
    ('DELETE', '/todos/1')
])
def test_token_invalido_em_rota_protegida_retorna_401(
    client, auth_headers, tipo_token, metodo, rota
):
    # Token válido
    token_valido = auth_headers['Authorization'].split(' ')[1]

    # Ler o payload sem validar a assinatura
    payload = jwt.decode(
        token_valido,
        options={'verify_signature': False}
    )

    if tipo_token == 'adulterado':
        partes = token_valido.split('.')
        assinatura = partes[2]

        # Alterar o primeiro caractere da assinatura
        novo_inicio = 'A' if assinatura[0] != 'A' else 'B'
        partes[2] = novo_inicio + assinatura[1:]

        token = '.'.join(partes)

    elif tipo_token == 'assinatura_errada':
        token = jwt.encode(
            payload,
            'chave_secreta_errada_comprida_para_testes',
            algorithm='HS256'
        )

    elif tipo_token == 'expirado':
        payload['exp'] = int(time.time()) - 3600

        token = jwt.encode(
            payload,
            os.environ['SECRET_KEY'],
            algorithm='HS256'
        )

    elif tipo_token == 'sem_sub':
        payload.pop('sub')
        token = jwt.encode(
            payload,
            os.environ['SECRET_KEY'],
            algorithm='HS256'
        )

    elif tipo_token == 'sub_invalido':
        payload['sub'] = 'abc'
        token = jwt.encode(
            payload,
            os.environ['SECRET_KEY'],
            algorithm='HS256'
        )

    headers = {'Authorization': f'Bearer {token}'}

    resposta = client.request(
        metodo,
        rota,
        headers=headers,
        json={'title': 'Teste de token inválido'}
        if metodo in ('POST', 'PUT')
        else None
    )

    assert resposta.status_code == 401
