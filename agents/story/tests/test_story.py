"""
Testes básicos de Story — valida que a API responde corretamente.
Execute: python -m pytest tests/ -v
"""
import pytest
import httpx

BASE_URL = "http://localhost:8001"


@pytest.mark.asyncio
async def test_health():
    async with httpx.AsyncClient() as client:
        r = await client.get(f"{BASE_URL}/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "vivo"
    assert data["agente"] == "story"
    assert "ciclos_restantes" in data


@pytest.mark.asyncio
async def test_missao_basica():
    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.post(
            f"{BASE_URL}/missao",
            json={"descricao": "Crie um script viral sobre IA em 140 caracteres"},
        )
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "sucesso"
    assert len(data["resposta"]) > 10
    assert data["ciclos_consumidos"] > 0
    assert isinstance(data["neuro_ativos"], list)
    assert "na1" in data["neuro_ativos"]


@pytest.mark.asyncio
async def test_missao_basica_com_campo_missao():
    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.post(
            f"{BASE_URL}/missao",
            json={
                "missao": "Como podemos abordar um cliente que acha nosso SaaS caro, mas precisa desesperadamente da nossa automação?",
                "prioridade": "alta",
            },
        )
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "sucesso"
    assert len(data["resposta"]) > 10


@pytest.mark.asyncio
async def test_missao_invalida():
    async with httpx.AsyncClient() as client:
        r = await client.post(f"{BASE_URL}/missao", json={"descricao": "ab"})
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_dna():
    async with httpx.AsyncClient() as client:
        r = await client.get(f"{BASE_URL}/dna")
    assert r.status_code == 200
    data = r.json()
    assert data["name"] == "story"
    assert "cpf_modelo_inicial" in data
