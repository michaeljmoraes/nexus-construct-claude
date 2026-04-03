# Erro Fértil — 2026-04-03 — DNA Lab paths e deploy

## Sintoma
Sistema reporta "agente criado", mas sem container novo saudável.

## Aprendizado coletivo
1. "Criado" deve significar materialização + implantação + health.
2. Paths em serviços containerizados precisam de fallback dinâmico, nunca hardcode único.
3. Nomes de imagem/container devem ser normalizados para minúsculo antes do Docker build/run.
4. Geração de agente deve validar dependências de bootstrap (`cpf.py`, `shared/`) antes da implantação.

## Novo contrato operacional
Checklist obrigatório em toda criação DNA Lab:
- [ ] artefatos host em `agents/<nome>/`
- [ ] `cpf.py` presente quando requerido
- [ ] build context contém `shared/`
- [ ] container `Up`
- [ ] `/health` 200

## Resultado aplicado
Regressão eliminada com `AgenteTest01` estável em `localhost:5002`.
