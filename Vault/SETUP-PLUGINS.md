# Setup de Plugins do Obsidian - Nexus Vault

## Plugins Necessários (Fase 0)

### 1. Dataview
**Descrição:** Permite queries e visualizações dinâmicas dos dados do vault
**Instalação:**
1. Abra Obsidian
2. Settings → Community Plugins → Browse
3. Procure por "Dataview"
4. Clique em Install
5. Após instalação, clique em Enable

**Para que serve no Nexus:**
- Listar agentes por casa (Corvinal, Sonserina, etc)
- Visualizar legado score de todos os agentes
- Queries de contribuições no Egregor
- Dashboards de status da civilização

### 2. Obsidian Git
**Descrição:** Integração com Git para versionamento automático
**Instalação:**
1. Settings → Community Plugins → Browse
2. Procure por "Obsidian Git"
3. Clique em Install
4. Após instalação, clique em Enable

**Configuração:**
1. Settings → Obsidian Git
2. Ative "Auto backup" (recomendado: 5 minutos)
3. Configure commit message: `vault backup: {{date}}`

**Para que serve no Nexus:**
- Backup automático de todas as memórias
- Histórico de evolução da civilização
- Sincronização entre dispositivos (se usar remote)

---

## Verificação

Após instalar os plugins, verifique:

✅ Settings → Community Plugins → Installed plugins deve mostrar:
- Dataview (enabled)
- Obsidian Git (enabled)

✅ Estrutura de pastas criada:
```
Nexus Vault/
├── agentes/
├── egregor/
├── biblioteca/
├── vilas/
└── cronologia/
```

---

## Próximos Passos

Após configurar os plugins:
1. ✅ Vault configurado
2. ⏳ Aguardando Fase 1 - Docker Compose
3. ⏳ Criação dos primeiros agentes

---

**Status:** Fase 0 - Obsidian configurado ✅
