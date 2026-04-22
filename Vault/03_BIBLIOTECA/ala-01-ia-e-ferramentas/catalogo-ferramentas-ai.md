# Catálogo de Ferramentas AI

Conexoes: [[03_BIBLIOTECA/ala-01-ia-e-ferramentas/ia-e-ferramentas]] [[00_CIVILIZACAO/arquitetura/mapa-tecnologico-completo]]

Fonte: `AI_Tools.jsx` — repositório curado de ferramentas AI, skills e plugins (Mar–Abr 2026).

---

## Gestão de Conhecimento

| Ferramenta | Descrição | URL | Adicionado |
| --- | --- | --- | --- |
| MemPalace | Sistema de memória AI com maior score benchmarked (96.6% raw, 100% hybrid no LongMemEval). ChromaDB + semantic search. Knowledge Graph temporal com SQLite. MCP nativo. MIT. | [github](https://github.com/milla-jovovich/mempalace) | Abr/2026 |
| Claude Code + Obsidian Integration | Conexão para resolver amnésia de curto prazo das IAs via leitura/escrita no vault Obsidian. | [anthropic](https://www.anthropic.com/claude-code) | Mar/2026 |
| NotebookLM-py | API Python não-oficial para Google NotebookLM. Acesso programático via Python, CLI e agentes. | [github](https://github.com/teng-lin/notebooklm-py) | Mar/2026 |
| Graph RAG (Microsoft) | Recuperação baseada em grafos de conhecimento, superior ao RAG vetorial simples. | [github](https://github.com/microsoft/graphrag) | Mar/2026 |
| LlamaIndex | Framework de RAG para conectar LLMs a dados externos. Indexação, retrieval e síntese. | [github](https://github.com/run-llama/llama_index) | Mar/2026 |
| Haystack (deepset) | Framework open-source para pipelines RAG e NLP em produção. Modular e testável. | [github](https://github.com/deepset-ai/haystack) | Mar/2026 |
| Vectara | Plataforma RAG gerenciada com anti-hallucination nativo. Ideal quando precisão > personalização. | [site](https://vectara.com/) | Mar/2026 |

---

## Interface / IDE / CLI

| Ferramenta | Descrição | URL | Adicionado |
| --- | --- | --- | --- |
| Claude Code | CLI oficial Anthropic para codificação via terminal. GA Mai/2025. | [anthropic](https://www.anthropic.com/claude-code) | Mar/2026 |
| Cowork (Anthropic) | Desktop app Anthropic para não-devs. Computer use (macOS), connectors (Slack, Drive, Notion, Figma), plugins enterprise. | [site](https://claude.com/product/cowork) | Mar/2026 |
| Warp AI | Agente IA nativo do terminal Warp com consciência de sistema e fluxos visuais. | [site](https://www.warp.dev/) | Mar/2026 |
| Cursor | IDE para desenvolvimento assistido por IA, fork do VS Code com integração profunda de LLMs. | [site](https://www.cursor.com/) | Mar/2026 |
| Dyad | App Builder local open-source (Apache 2.0). Alternativa ao Lovable/Bolt/v0, suporta modelos locais. | [github](https://github.com/dyad-sh/dyad) | Mar/2026 |
| Pixel Agents (pablodelucca) | Extensão VS Code que transforma log do Claude Code em escritório pixel art estilo Habbo Hotel. | [github](https://github.com/pablodelucca/pixel-agents) | Mar/2026 |
| OpenCode | CLI open-source MIT alternativo ao Claude Code. 75+ providers, 120K+ stars. Reutiliza subscrições (Copilot, ChatGPT Plus). | [github](https://github.com/sst/opencode) | Abr/2026 |
| Cline | Agente open-source VS Code, 5M+ installs. Zero markup, MCP first-class, Plan/Act mode. 75+ providers. | [github](https://github.com/cline/cline) | Abr/2026 |
| Aider | CLI open-source para pair programming via git patches. Ideal para workflows git-centric. | [github](https://github.com/Aider-AI/aider) | Abr/2026 |
| Google Antigravity | IDE agent-first do Google (Nov/2025). Fork do VS Code com múltiplos agentes paralelos (Mission Control). Suporta Gemini 3, Claude, GPT. | [site](https://antigravity.google/) | Abr/2026 |
| 21st.dev | Biblioteca de componentes UI gerados por AI para React/Next.js. Magic component generation via prompts. | [site](https://21st.dev/) | Abr/2026 |

---

## Orquestração de Agentes

| Ferramenta | Descrição | URL | Adicionado |
| --- | --- | --- | --- |
| Ruflo (ex-Claude Flow) | Plataforma líder de orquestração multi-agente para Claude. 60+ agentes, 259 ferramentas MCP, swarm intelligence. v3.5 estável. | [github](https://github.com/ruvnet/ruflo) | Mar/2026 |
| CrewAI | Framework para equipes de agentes com papéis definidos. Ideal para pipelines colaborativos complexos. | [github](https://github.com/crewAIInc/crewAI) | Mar/2026 |
| AutoGen (Microsoft) | Framework Microsoft para sistemas multi-agente conversacionais com código, browsing e tools. | [github](https://github.com/microsoft/autogen) | Mar/2026 |
| LangGraph | Framework LangChain para agentes stateful com grafos cíclicos. Suporta loops, ramificações e persistência. | [github](https://github.com/langchain-ai/langgraph) | Mar/2026 |
| ChatDev 2.0 | Framework visual para criar "empresas virtuais" de agentes (CEO, CTO, Programmer). | [github](https://github.com/OpenBMB/ChatDev) | Mar/2026 |
| agency-agents (msitarzewski) | Coleção com 50+ agentes especialistas prontos. Compatível com Claude Code, Cursor, Copilot. | [github](https://github.com/msitarzewski/agency-agents) | Mar/2026 |
| NanoBot (HKUDS) | Assistente pessoal ultra-leve. MCP nativo, múltiplos canais (Telegram, Discord, Slack). | [github](https://github.com/HKUDS/nanobot) | Mar/2026 |
| PicoClaw (sipeed) | Agente Edge AI ultra-leve em Go. <10MB RAM, boot <1s, hardware $10 (RISC-V/ARM/x86), MCP nativo. | [github](https://github.com/sipeed/picoclaw) | Mar/2026 |
| MiroFish | Motor de predição multi-agentes. Seed materials → mundo digital paralelo com milhares de agentes. GraphRAG + OASIS engine. | [github](https://github.com/666ghj/MiroFish) | Mar/2026 |
| Twin | Plataforma cloud para agentes autônomos de negócio sem código. $10M seed, 100K+ agentes em beta. Vendas, logística, finanças, marketing. | [site](https://twin.so/) | Abr/2026 |
| DeepCode (HKUDS) | Framework agentic coding open-source. Converte papers, texto e URLs em código de produção via multi-agentes. MIT. | [github](https://github.com/HKUDS/DeepCode) | Abr/2026 |
| Skywork AI | Agente all-in-one com deep research. Gera docs, slides, planilhas, podcasts e páginas web. | [site](https://skywork.ai/) | Abr/2026 |
| Deep Agent | Agente autônomo para tarefas complexas multi-step com deep research. | [site](https://deepagent.ai/) | Abr/2026 |
| Vy (Vercept) | Agente AI autônomo da Vercept para automação de tarefas e workflows. | [site](https://vercept.ai/) | Abr/2026 |
| Future House | Agentes científicos para pesquisa e descoberta. Automação de processos de pesquisa científica. | [site](https://www.futurehouse.org/) | Abr/2026 |

---

## Modelos e Infraestrutura

| Ferramenta | Descrição | URL | Adicionado |
| --- | --- | --- | --- |
| Ollama | Orquestrador para LLMs locais via GPU/CPU. API OpenAI-compatível em localhost:11434. | [site](https://ollama.com/) | Mar/2026 |
| DeepSeek v3 | Alta performance com arquitetura mHC (Manifold-Constrained Hyper-Connections). | [site](https://www.deepseek.com/) | Mar/2026 |
| Claude 3.7 Sonnet | Modelo Anthropic para raciocínio complexo e Thinking Mode. Base do Claude Code. | [anthropic](https://www.anthropic.com/claude-code) | Mar/2026 |
| Gemma 4 (Google DeepMind) | Open-source Apache 2.0. 4 variantes E2B/E4B/26B MoE/31B Dense. Thinking mode, 128K-256K contexto. Abr/2026. | [ollama](https://ollama.com/library/gemma4) | Abr/2026 |
| Grok (xAI) | Modelo multimodal xAI com acesso em tempo real ao X/Twitter. | [site](https://grok.com/) | Mar/2026 |
| MiMo-V2-Pro / Hunter Alpha (Xiaomi) | 1T parâmetros, 42B ativos (MoE), contexto 1M tokens. Benchmarks ao nível de GPT-5.2 e Claude Opus. | [openrouter](https://openrouter.ai/openrouter/hunter-alpha) | Mar/2026 |
| bitnet.cpp (Microsoft) | Framework 1-bit para inferência de LLMs. Modelos 100B em CPU sem GPU — 6.17x mais rápido, 82.2% menos energia. | [github](https://github.com/microsoft/BitNet) | Mar/2026 |
| Qwen (Alibaba) | Família open-weight Alibaba Cloud. Qwen3.5: multimodal nativo, 397B MoE, 201 idiomas. | [site](https://chat.qwen.ai/) | Mar/2026 |
| QwQ-32B | Modelo de raciocínio Qwen, similar ao o1. 32K contexto, Apache 2.0. | [hf](https://huggingface.co/Qwen/QwQ-32B) | Mar/2026 |
| Qwen3-Max-Thinking | Flagship Alibaba com hybrid thinking mode on/off. Web search, extrator e code interpreter nativos. | [alibaba](https://www.alibabacloud.com/help/en/model-studio/models) | Mar/2026 |
| Qwen3.5 (multimodal) | Primeiro Qwen com suporte multimodal nativo (texto, imagem, vídeo). Open-weight, 397B MoE. Fev/2026. | [hf](https://huggingface.co/Qwen/Qwen3.5) | Mar/2026 |
| Qwen3-Omni | Omnimodal: texto, áudio, imagem, vídeo; gera fala em tempo real. Apache 2.0. | [github](https://github.com/QwenLM/Qwen3-Omni) | Mar/2026 |
| Qwen3-VL | Visão computacional Alibaba. Vision transformer + LLM. Reconhecimento, análise e geração de conteúdo. | [hf](https://huggingface.co/Qwen/Qwen3-VL-7B-Instruct) | Mar/2026 |
| Qwen3-TTS | TTS open-source Alibaba. Geração expressiva, streaming, voice design e voice cloning. Apache 2.0. | [github](https://github.com/QwenLM/Qwen3-TTS) | Mar/2026 |
| Qwen-Image | Geração e edição de imagens Alibaba. Renderização de texto bilíngue CN/EN, edição precisa. | [github](https://github.com/QwenLM/Qwen-Image) | Mar/2026 |
| qwen-code | Agente de terminal open-source Alibaba (alternativa ao Claude Code). TypeScript, Apache 2.0. | [github](https://github.com/QwenLM/qwen-code) | Abr/2026 |
| Qwen-Agent | Framework para agentes sobre Qwen 3+. Function Calling, MCP, Code Interpreter, RAG, Chrome extension. | [github](https://github.com/QwenLM/Qwen-Agent) | Mar/2026 |

---

## Automação e Mídia

| Ferramenta | Descrição | URL | Adicionado |
| --- | --- | --- | --- |
| Playwright MCP | Controle de navegador real via MCP para automação web com Claude Code. | [github](https://github.com/microsoft/playwright-mcp) | Mar/2026 |
| n8n | Plataforma de workflow automation. Conecta todas as ferramentas e agentes do ecossistema. | [site](https://n8n.io/) | Mar/2026 |
| ElevenLabs | TTS e voice cloning de alta fidelidade. API para 29 idiomas, clonagem com poucos segundos de áudio. | [site](https://elevenlabs.io/) | Mar/2026 |
| Kling.ai | API de geração de vídeo de alta fidelidade para Reels e conteúdo dinâmico. | [site](https://klingai.com/) | Mar/2026 |
| Manus AI | Agente autônomo para gestão e postagem nativa em redes sociais (Instagram/WhatsApp). | [site](https://manus.ai/) | Mar/2026 |
| HeyGen | Vídeos com avatares AI realistas e lip sync preciso. Apresentações, cursos, múltiplos idiomas. | [site](https://www.heygen.com/) | Mar/2026 |
| Synthesia | Plataforma enterprise de vídeos com avatares AI. SOC2, SSO, 140+ idiomas. | [site](https://www.synthesia.io/) | Mar/2026 |
| Higgsfield | Produção cinematográfica AI. 15+ modelos (Sora 2, Kling 3.0, Veo 3.1, WAN 2.5). Physics óptica real, Soul Cast para atores AI. | [site](https://higgsfield.ai/) | Mar/2026 |
| LTX-2 (Lightricks) | Geração audiovisual open-source. Primeiro a gerar vídeo 4K/50fps com áudio sincronizado. 19B params, Apache 2.0. | [github](https://github.com/Lightricks/LTX-2) | Mar/2026 |
| Runway (Aleph) | Geração e edição de vídeo profissional. Gen-3 Alpha com motion control e camera presets. | [site](https://runwayml.com/) | Abr/2026 |
| Veo 3 (Google) | Modelo de vídeo frontier Google DeepMind. Áudio nativo, 4K output, física realista. | [google](https://deepmind.google/technologies/veo/) | Abr/2026 |
| Seedance 2.0 (ByteDance) | Modelo de vídeo multimodal. 12 inputs simultâneos, áudio nativo, 2K@15s. Via Dreamina/CapCut e API. | [site](https://seedance2.ai/) | Abr/2026 |
| HuMo (ByteDance) | Vídeo human-centric. Lip sync preciso, identidade consistente, 720p@25fps. 1.7B/17B. Apache 2.0. | [github](https://github.com/Phantom-video/HuMo) | Abr/2026 |
| Wan 2.6 (Alibaba) | Open-source de vídeo. T2V, I2V, R2V. 1080p@24fps. Base do HuMo e LTX-2. | [hf](https://huggingface.co/Wan-AI/Wan2.1-T2V-1.3B) | Abr/2026 |
| Hailuo AI | Geração de vídeo da MiniMax. Forte em física realista e movimentos de câmera. API Hailuo 2.3. | [site](https://hailuoai.com/) | Abr/2026 |
| LongCat AI | Vídeos coerentes de longa duração. Converte prompts/imagens/footage em vídeos de minutos. Freemium. | [site](https://longcat.video/) | Mar/2026 |
| Opus Clip | Clipping e repurposing de vídeos com AI. Extrai melhores momentos para short-form. Auto-captions. | [site](https://www.opus.pro/) | Abr/2026 |
| Krea.ai | Geração de imagem/vídeo em tempo real. Canvas interativo, upscaling, animação. | [site](https://www.krea.ai/) | Abr/2026 |
| LTX Studio | Studio de produção de vídeo AI da Lightricks. Interface com storyboard e character consistency. | [site](https://ltx.studio/) | Abr/2026 |
| Pippit (ByteDance) | Marketing e criação de vídeo. Integra Seedance 2.0, templates de anúncio. | [site](https://www.pippit.com/) | Abr/2026 |
| NanoBanana Pro (Google) | Geração e edição de imagens DeepMind. Edição conversacional multi-turn, consistência de personagens, até 4K. | [site](https://nanobanana.im/) | Abr/2026 |
| Weavy / Figma Weave | Plataforma criativa node-based (adquirida Figma). Unifica Runway, Flux, Veo, Ideogram, NanoBanana em canvas. | [site](https://weave.figma.com/) | Abr/2026 |
| WorldView | Inteligência geoespacial tática em tempo real. Globe 3D (CesiumJS) com voos, satélites, terremotos, tráfego. | [github](https://github.com/kevtoe/worldview) | Mar/2026 |
| Hera | Motion designer AI — texto → motion graphics profissionais. Substitui After Effects para infográficos. YC-backed. | [site](https://hera.video/) | Abr/2026 |
| Ovi (Character.AI) | Geração vídeo + áudio simultâneos. Twin backbone 5B. 960p@24fps, lip-sync multilíngue. MIT. | [github](https://github.com/character-ai/Ovi) | Abr/2026 |
| HoloCine | Vídeos multi-shot longos e coerentes (CVPR 2026). Consistência de personagens entre cenas. Open-source WAN 2.2. | [github](https://github.com/yihao-meng/HoloCine) | Abr/2026 |
| Pomelli (Google Labs) | Marketing AI para PMEs. Business DNA → campanhas on-brand. Photoshoot (foto → estúdio), Animate (imagem → vídeo). | [labs.google](https://labs.google.com/pomelli) | Abr/2026 |
| Synthmind | Automação de conteúdo para redes sociais. Identifica trends virais, gera posts, automatiza engajamento. | [site](https://synthmind.app/) | Abr/2026 |
| Waver 1.0 | T2V e I2V cinematográfico. 1080p com modelagem de movimento superior. | [site](https://www.waverai.app/) | Abr/2026 |
| AutoDraft.in | Criação de animações e motion graphics com AI. | [site](https://autodraft.in/) | Abr/2026 |
| Boba Anime | Geração de animações estilo anime a partir de prompts. | [site](https://boba.ai/) | Abr/2026 |
| Pixel Agents (Arcadia) | Visão computacional para interação com GUIs. Repositório unificado com a extensão VS Code. | [github](https://github.com/pablodelucca/pixel-agents) | Mar/2026 |
| Astra (Google) | Agente multimodal em tempo real. Vê, ouve e responde ao ambiente via câmera e microfone. | [google](https://deepmind.google/technologies/gemini/project-astra/) | Abr/2026 |

---

## Claude Code — Skills Oficiais

| Skill | Descrição | URL |
| --- | --- | --- |
| data-visualization | Criação de gráficos e visualizações profissionais. | [docs](https://code.claude.com/docs) |
| gh-cli | Gestão completa de repositórios GitHub via terminal. | [docs](https://code.claude.com/docs) |
| spreadsheet | Manipulação inteligente de planilhas Excel. | [docs](https://code.claude.com/docs) |
| ceo-advisor | Consultoria estratégica executiva. | [docs](https://code.claude.com/docs) |
| n8n-conventions | Padrões e convenções para automação de workflows no n8n. | [docs](https://code.claude.com/docs) |

---

## Claude Code — Skills Comunidade

| Skill | Descrição | URL |
| --- | --- | --- |
| Frontend Design | Interfaces production-level. Design systems, tipografia bold, UI brand-ready. | [github](https://github.com/anthropics/skills/tree/main/frontend-design) |
| Canvas Design | Gráficos para redes sociais, posters, thumbnails e covers. Entrega PNGs e PDFs. | [github](https://github.com/anthropics/skills/tree/main/canvas-design) |
| Algorithmic Art | Artwork generativo com p5.js — fractais, composições geométricas. | [github](https://github.com/anthropics/skills/tree/main/algorithmic-art) |
| Theme Factory | Paletas de cores completas a partir de um único prompt. | [github](https://github.com/anthropics/skills/tree/main/theme-factory) |
| Web Artifacts Builder | Linguagem natural → componentes web funcionais (calculadoras, dashboards, widgets). | [github](https://github.com/anthropics/skills/tree/main/web-artifacts-builder) |
| Superpowers | Suite com 20+ capacidades: TDD, debugging estruturado e pipeline plano-execução. | [github](https://github.com/obra/superpowers) |
| Debugging | Framework de debugging em 4 fases focado em causa raiz. | [github](https://github.com/obra/superpowers) |
| File Search | Navegação com ripgrep e ast-grep. Busca ultrarrápida em codebases grandes. | [github](https://github.com/massgen/MassGen) |
| Optimization | Token reduction, prompt structuring e KV-cache optimization. | [github](https://github.com/muratcankoylan/Agent-Skills-for-Cont) |
| Skill Creator | Meta-skill: descreva um processo e gera SKILL.md automaticamente. | [github](https://github.com/anthropics/skills/tree/main/skill-creator) |
| Remotion | Criação de vídeo via React/Remotion. Scripting, animação e rendering. | [github](https://github.com/remotion-dev/remotion) |
| Marketing Skills | 20+ capacidades: CRO, copywriting, SEO, email sequences, growth. | [github](https://github.com/coreyhaines31/marketingskills) |
| Claude SEO | Auditorias de SEO, análise técnica, schema markup, AI-driven discovery. | [github](https://github.com/AgriciDaniel/claude-seo) |
| Brand Guideline | Identidade de marca → sistema reutilizável. Branding consistente em todos os outputs. | [github](https://github.com/anthropics/skills/tree/main/brand-guidelines) |
| NotebookLM Skill | Bridge Claude-NotebookLM: summaries, mind maps e flashcards. | [github](https://github.com/PleasePrompto/notebooklm-skill) |
| Obsidian Skills (kepano) | Do CEO do Obsidian. Auto-tagging, auto-linking e integração vault-native. | [github](https://github.com/kepano/obsidian-skills) |
| Excel MCP Server | Manipulação de dados Excel sem Microsoft Excel. Automação e relatórios via CLI. | [github](https://github.com/haris-musa/excel-mcp-server) |

---

## Claude Code — Plugins

| Plugin | Descrição | URL |
| --- | --- | --- |
| Code Review Plugin | Múltiplos agentes em paralelo para review de PRs: segurança, performance, boas práticas. | [github](https://github.com/anthropics/claude-code/tree/main/plugins/code-review) |
| agentskill.sh | Diretório com 106.000+ skills para Claude Code, Cursor, Copilot, Windsurf e 20+ ferramentas AI. | [site](https://agentskill.sh) |
| Everything Claude Code | 47 subagentes, 181 skills, 79 slash commands, hooks de segurança, 14 MCP configs. 121k+ stars. | [github](https://github.com/affaan-m/everything-claude-code) |
| GitNexus | Knowledge graph de codebase via Tree-sitter + KuzuDB. 7 ferramentas MCP, 23.8k stars. `npx gitnexus analyze`. | [github](https://github.com/abhigyanpatwari/GitNexus) |

---

## Ferramentas Genéricas

| Ferramenta | Descrição | URL | Adicionado |
| --- | --- | --- | --- |
| Perplexity | Motor de busca com AI que cita fontes em tempo real. | [site](https://perplexity.ai/) | Mar/2026 |
| Notion AI | AI integrada ao Notion para resumir, redigir, traduzir e organizar. | [notion](https://www.notion.so/product/ai) | Mar/2026 |
| Gamma | Apresentações, documentos e páginas web a partir de texto. Alternativa ao PowerPoint/Notion. | [site](https://gamma.app/) | Mar/2026 |
| Beautiful.ai | Criação de apresentações com AI. Focada em pitch decks profissionais. | [site](https://www.beautiful.ai/) | Mar/2026 |
| Blackbox.ai | Provider alternativo via API compatível com OpenAI. Usado como fallback no ANTHROPIC_BASE_URL override. | [site](https://app.blackbox.ai/) | Mar/2026 |
| Jasper | Copywriting assistido por AI: blogs, anúncios, emails, social media. | [site](https://www.jasper.ai/) | Mar/2026 |
| Zapier | Automação no-code com 6000+ apps. Alternativa simples ao n8n sem servidor próprio. | [site](https://zapier.com/) | Mar/2026 |
| Make (ex-Integromat) | Automação visual mais poderosa que Zapier. Suporta lógica complexa, loops e transformações. | [site](https://www.make.com/) | Mar/2026 |
| DALL-E (OpenAI) | Geração de imagens OpenAI. Integrado ao ChatGPT. Forte em composições criativas. | [openai](https://openai.com/dall-e-3) | Mar/2026 |
| Suno AI | Geração de músicas completas (vocal + instrumental) a partir de texto. | [site](https://suno.com/) | Mar/2026 |
| Descript | Editor de vídeo/podcast baseado em texto. Overdub para clonagem de voz. | [site](https://www.descript.com/) | Mar/2026 |
| Monica AI | Assistente AI all-in-one como extensão de browser. Acessa múltiplos modelos. | [site](https://monica.im/) | Mar/2026 |
| Poe (Quora) | Plataforma para múltiplos modelos AI (Claude, GPT, Gemini, Llama). Cria bots personalizados. | [site](https://poe.com/) | Mar/2026 |
| Freepik | Recursos visuais com geração de imagens por AI (Pikaso). Banco de imagens, vetores, templates. | [site](https://www.freepik.com/) | Mar/2026 |
| FREEP!K Spaces | Workspace criativo Freepik com múltiplos modelos AI integrados. | [site](https://www.freepik.com/pikaso) | Mar/2026 |
| Apify | Web scraping e automação. 1500+ atores prontos. API, SDK Python/JS, integração n8n. | [site](https://apify.com/) | Abr/2026 |
| Topaz Labs | Suite de upscaling/enhancement de imagens e vídeos. Video AI, Photo AI, Gigapixel. Padrão da indústria. | [site](https://www.topazlabs.com/) | Abr/2026 |
| Kimi (Moonshot AI) | Assistente AI china. Contexto 1M tokens, forte em documentos longos. Alternativa ao Claude/GPT no mercado asiático. | [site](https://kimi.ai/) | Abr/2026 |
| Dora AI | Websites com animações e 3D via AI. Motion design nativo a partir de prompts. | [site](https://www.dora.run/) | Abr/2026 |
| Unicorn Studio | Motion design e experiências web interativas. Animações WebGL sem código. | [site](https://www.unicorn.studio/) | Abr/2026 |
| Flowith | Workflows AI com interface canvas. Conecta múltiplos modelos em fluxos visuais. | [site](https://flowith.io/) | Abr/2026 |
| Deta Surf | Browser AI com contexto de navegação. Agente nativo para pesquisa e automação. | [site](https://deta.surf/) | Abr/2026 |
| LightPDF | Suite PDF com AI. Conversa com PDFs, extração, tradução, conversão. | [site](https://lightpdf.com/) | Abr/2026 |
| Abacus AI | Plataforma enterprise para chatbots, agentes e modelos customizados. ChatLLM Teams multi-modelo. | [site](https://abacus.ai/) | Abr/2026 |
| Mindy AI | Assistente pessoal via email. Pesquisa, agendamento e comunicação por email. | [site](https://mindy.com/) | Abr/2026 |
| Mocha | App builder full-stack para não-técnicos. DB, auth, email, analytics, pagamentos integrados. YC-backed. | [site](https://getmocha.com/) | Abr/2026 |
| DeepSite V2 | Gerador de sites via AI no HuggingFace Spaces. Landing pages, portfolios e apps web. | [site](https://linusorii-deepsite-v2.hf.space/) | Abr/2026 |
| Lovart.ai | Design e criação visual com AI. Geração de imagem com ferramentas de design. | [site](https://lovart.ai/) | Abr/2026 |
| Kittl.ai | Design gráfico com AI. Templates profissionais, logos e brand assets. Forte em typography. | [site](https://www.kittl.com/) | Abr/2026 |
| Blink.new | Criação rápida de sites e apps com AI. Zero setup, deploy instantâneo. | [site](https://blink.new/) | Abr/2026 |
| Enhancor.ai | Enhancement e upscaling de imagens. Remove ruído e aumenta resolução automaticamente. | [site](https://enhancor.ai/) | Abr/2026 |
| Lupa.ai | Análise e geração de imagens com AI. Pesquisa visual e extração de informações. | [site](https://lupa.ai/) | Abr/2026 |
