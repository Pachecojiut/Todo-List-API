def test_docs_abre(client):
    resposta = client.get('/docs')
    assert resposta.status_code == 200





