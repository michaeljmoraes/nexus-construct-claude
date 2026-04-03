# Ferramentas Nexus Construct

Utilitários para configuração e gerenciamento do sistema.

---

## 🔐 Gerador de NEXUS_FOUNDER_KEY

Script para gerar chaves criptograficamente seguras para autenticação do sistema.

### Uso

```bash
# Básico (gera uma chave com prefixo padrão)
python tools/generate_founder_key.py

# Gerar múltiplas chaves
python tools/generate_founder_key.py --count 5

# Alterar comprimento
python tools/generate_founder_key.py --length 64

# Sem prefixo
python tools/generate_founder_key.py --no-prefix

# Prefixo customizado
python tools/generate_founder_key.py --prefix "nexus_dev_"
```

### Opções

| Opção | Curto | Descrição | Padrão |
|-------|-------|-----------|--------|
| `--length` | `-l` | Comprimento da chave | 32 |
| `--prefix` | `-p` | Prefixo da chave | nexus_ |
| `--no-prefix` | - | Gera sem prefixo | False |
| `--count` | `-c` | Número de chaves | 1 |

### Segurança

- Usa `secrets` do Python para geração criptograficamente segura
- Apenas caracteres alfanuméricos (a-z, A-Z, 0-9)
- Nunca compartilhe ou comite chaves geradas
- Adicione ao `.env` e mantenha o arquivo fora do controle de versão

---

## 🔄 Provider Manager

Gerenciador unificado de provedores LLM (Claude, Blackbox, OpenRouter).

### Uso Python

```bash
# Listar provedores disponíveis
python tools/provider_manager.py list

# Ver configuração atual
python tools/provider_manager.py current

# Configurar provedor (salva no .env)
python tools/provider_manager.py set bb-claude

# Configurar apenas para sessão atual (não salva)
python tools/provider_manager.py set native --no-persist

# Usar .env customizado
python tools/provider_manager.py set bb-free --env-path /caminho/custom/.env
```

### Uso Windows (Menu Interativo)

```cmd
# Executa menu interativo
tools\claude-switch.bat
```

### Provedores Disponíveis

| Código | Nome | Custo | Performance |
|--------|------|-------|-------------|
| `bb-claude` | Blackbox AI - Claude Sonnet 4.5 | Gratuito | Alta |
| `bb-free` | Blackbox AI - DeepSeek Chat | Gratuito/Ilimitado | Boa |
| `native` | Anthropic Native - Claude 3.5 | Pago | Máxima |
| `openrouter-claude` | OpenRouter - Claude 3.5 | Variável | Alta |
| `openrouter-gpt4` | OpenRouter - GPT-4 Turbo | Variável | Alta |

### Como Funciona

1. **Lê configuração atual** do arquivo `.env`
2. **Atualiza variáveis**:
   - `ANTHROPIC_BASE_URL`
   - `ANTHROPIC_MODEL`
   - `ANTHROPIC_AUTH_TOKEN` (quando necessário)
3. **Preserva comentários** e estrutura do `.env`
4. **Aplica na sessão** atual (variáveis de ambiente)

### Exemplos de Uso

```bash
# Desenvolvimento: usar Blackbox gratuito
python tools/provider_manager.py set bb-claude

# Testes: usar DeepSeek free ilimitado
python tools/provider_manager.py set bb-free

# Produção: usar Anthropic oficial
python tools/provider_manager.py set native

# Experimentar GPT-4 sem comprometer .env
python tools/provider_manager.py set openrouter-gpt4 --no-persist
```

---

## 📁 Estrutura

```
tools/
├── README.md                    # Esta documentação
├── generate_founder_key.py      # Gerador de chaves seguras
├── provider_manager.py          # Gerenciador Python de provedores
├── claude-switch.bat            # Menu interativo Windows
└── server.jar                   # Minecraft server (para V1.0)
```

---

## 🔧 Requisitos

- Python 3.11+
- Windows (para .bat) ou Linux/macOS (para .sh)
- Acesso ao arquivo `config/.env` do projeto

---

## 💡 Dicas

1. **Use `bb-claude` para desenvolvimento** - gratuito e performático
2. **Use `bb-free` para testes intensivos** - ilimitado
3. **Use `native` para produção** - máxima qualidade
4. **Configure `--no-persist`** para experimentar sem alterar .env
