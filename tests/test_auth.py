import pytest


def test_cadastro_retorna_201_com_dados_validos(client):
    resposta = client.post('/register', json={
        'name': 'Usuário Teste',
        'email': 'usuario@example.com',
        'password': 'senha-teste-123',
    })
    assert resposta.status_code == 201
    assert 'token' in resposta.json()

#!

def test_cadastro_retorna_409_com_email_repetido(client):
    resposta_1 = client.post('/register', json={
        'name': 'Usuário Teste',
        'email': 'duplicado@example.com',
        'password': 'senha-teste-123',
    })
    resposta_2 = client.post('/register', json={
        'name': 'Usuário Teste',
        'email': 'duplicado@example.com',
        'password': 'senha-teste-123',
    })
    assert resposta_1.status_code == 201
    assert resposta_2.status_code == 409


def test_cadastro_retorna_409_com_email_repetido_em_maiusculas(client):
    resposta_original = client.post('/register', json={
        'name': 'Usuário Teste',
        'email': 'case@example.com',
        'password': 'senha-teste-123',
    })
    resposta_maiusculas = client.post('/register', json={
        'name': 'Usuário Teste',
        'email': 'CASE@EXAMPLE.COM',
        'password': 'senha-teste-123',
    })
    assert resposta_original.status_code == 201
    # MySQL usa comparação de e-mail sem distinção entre maiúsculas/minúsculas
    # com a collation padrão instalada no banco de testes.
    assert resposta_maiusculas.status_code == 409


def test_login_retorna_token_com_credenciais_validas(client):
    resposta_cad = client.post('/register', json={
        'name': 'Usuário Teste',
        'email': 'login@example.com',
        'password': 'senha-teste-123',
    })
    assert resposta_cad.status_code == 201

    resposta_login = client.post('/login', json={
        'email': 'login@example.com',
        'password': 'senha-teste-123',
    })
    assert resposta_login.status_code == 200
    assert 'token' in resposta_login.json()

#!

def test_login_retorna_401_com_senha_incorreta(client):
    resposta_cad = client.post('/register', json={
        'name': 'Usuário Teste',
        'email': 'senha@example.com',
        'password': 'senha-teste-123',
    })
    assert resposta_cad.status_code == 201
    resposta_login = client.post('/login', json={
        'email': 'senha@example.com',
        'password': 'senha-teste-456',
    })
    assert resposta_login.status_code == 401

def test_login_retorna_401_com_email_inexistente(client):
    resposta_login_email_inexistente = client.post('/login', json={
        'email': 'inexistente@example.com',
        'password': 'senha-teste-123',
    })
    assert resposta_login_email_inexistente.status_code == 401

    assert resposta_login_email_inexistente.json()['detail'] == 'E-mail ou senha inválidos'


@pytest.mark.parametrize('password', ['curta', 'ã' * 37])
def test_cadastro_retorna_422_com_senha_invalida(client, password):
    resposta = client.post('/register', json={
        'name': 'Usuário Teste',
        'email': 'validacao@example.com',
        'password': password,
    })
    assert resposta.status_code == 422


def test_cadastro_retorna_422_com_email_invalido(client):
    resposta = client.post('/register', json={
        'name': 'Usuário Teste',
        'email': 'email-invalido',
        'password': 'senha-valida-123',
    })
    assert resposta.status_code == 422


def test_login_retorna_422_com_senha_gigante(client):
    resposta = client.post('/login', json={
        'email': 'ninguem@example.com',
        'password': 'x' * 100_000,
    })
    assert resposta.status_code == 422
