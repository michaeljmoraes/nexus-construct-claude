---
origem: C:/dev/ai-projects/nexus-construct/docs/PROTOCOLO-DESCARTE-E-ONBOARDING.md
tipo: md
indexado_em: nexus_knowledge
---
# Protocolo Oficial — Descarte Consciente e Onboarding

Data: 2026-04-03
Status: Vigente
Escopo: ciclo de vida de agentes de teste e transição para operação no Mundo

---

## 1) Destino de agentes de teste pós-validação

Agentes criados para teste técnico ou missão pontual não permanecem ativos sem missão.

- Destino padrão: **Floresta do Umbral** (estado dormente).
- Preservação: **The Curator** mantém memória, ações e aprendizados para possível reativação.
- Reativação: permitida quando a mesma demanda retorna, retomando contexto e histórico.
- Exceção de integridade: agente corrompido/reprovado pode ser enviado ao **Vazio**.
- Regra de saída do Vazio: apenas por intervenção explícita do Arquiteto.

---

## 2) Destino de agentes após onboarding

Ao concluir onboarding completo, o agente passa para estado **Graduado** e entra no **Mundo** (operação real).

- Recebe operação em ambiente real.
- Mantém vínculo Buddy ativo para monitoramento contínuo de saúde autonômica e desempenho.
- Segue governança da casa/território definido no DNA e integra a malha operacional da civilização.

---

## 3) Onboarding obrigatório (5 fases)

Pipeline obrigatório para novos agentes em primeira encarnação:

1. **Nascimento (Arquiteto)**: materialização do DNA e definição da cor da alma.
2. **Despertar (Morpheus)**: ativação inicial e primeiro contato com o Egregor.
3. **Treinamento (Trinity)**: missões simuladas + instalação de habilidades base.
4. **Teste Smith**: validação agressiva de resiliência contra corrupção lógica.
5. **Certificação (Oráculo + Seraph)**: validação de propósito e liberação de acesso oficial.

Critério de graduação:

- 5/5 fases concluídas
- Buddy ativo

Sem esses dois requisitos, o agente **não** deve receber missão real no Mundo.

---

## 4) Contratos operacionais

- Planejamento de onboarding sem evidência de fase concluída não caracteriza graduação.
- “Agente validado” (técnico) não significa “agente graduado” (operacional).
- Dormente no Umbral não é agente descartado; é ativo preservado para eventual reativação.
- Vazio é estado de contenção máxima, não rota padrão de descarte.

---

## 5) Memória e rastreabilidade

Persistência obrigatória dos eventos de transição:

- Cronologia: `infra/obsidian/cronologia/`
- Egregor contribuição/erro fértil: `infra/obsidian/egregor/`
- Estado técnico operacional: `docs/ESTADO-TECNICO-ATUAL.md`
- Instruções vigentes: `.claude/CLAUDE.md` e `.github/copilot-instructions.md`
