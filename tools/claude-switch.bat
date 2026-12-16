@echo off
REM ═══════════════════════════════════════════════════════════════
REM  NEXUS CONSTRUCT - CLAUDE PROVIDER SWITCHER
REM  Gerenciador unificado de provedores Claude/LLM
REM ═══════════════════════════════════════════════════════════════

setlocal enabledelayedexpansion

:MENU
cls
echo.
echo  ╔════════════════════════════════════════════════════════════╗
echo  ║         NEXUS CONSTRUCT - CLAUDE PROVIDER MANAGER         ║
echo  ╚════════════════════════════════════════════════════════════╝
echo.
echo  Selecione o provedor:
echo.
echo  [1] 🚀 Blackbox AI - Claude Sonnet 4.5 (Recomendado)
echo  [2] 💎 Blackbox AI - DeepSeek Chat (Free/Unlimited)
echo  [3] 🔵 Anthropic Native - Claude 3.5 Sonnet (Pago)
echo  [4] 🔧 OpenRouter - Múltiplos Modelos
echo  [5] 📝 Configurar manualmente (.env)
echo  [6] 📊 Ver configuração atual
echo  [0] ❌ Sair
echo.
set /p choice="Escolha uma opção: "

if "%choice%"=="1" goto BB_CLAUDE
if "%choice%"=="2" goto BB_FREE
if "%choice%"=="3" goto NATIVE
if "%choice%"=="4" goto OPENROUTER
if "%choice%"=="5" goto EDIT_ENV
if "%choice%"=="6" goto SHOW_CONFIG
if "%choice%"=="0" goto END
goto MENU

:BB_CLAUDE
cls
echo.
echo  ╔════════════════════════════════════════════════════════════╗
echo  ║    🚀 BLACKBOX AI - CLAUDE SONNET 4.5                     ║
echo  ╚════════════════════════════════════════════════════════════╝
echo.
set ANTHROPIC_BASE_URL=https://api.blackbox.ai
set ANTHROPIC_AUTH_TOKEN=%BLACKBOX_API_KEY%
set ANTHROPIC_MODEL=blackboxai/anthropic/claude-sonnet-4.5
echo  ✅ Configurado: Blackbox Proxy + Claude Sonnet 4.5
echo  💰 Custo: Gratuito via Blackbox
echo  ⚡ Performance: Alta (Sonnet 4.5)
goto LAUNCH

:BB_FREE
cls
echo.
echo  ╔════════════════════════════════════════════════════════════╗
echo  ║    💎 BLACKBOX AI - DEEPSEEK CHAT FREE                    ║
echo  ╚════════════════════════════════════════════════════════════╝
echo.
set ANTHROPIC_BASE_URL=https://api.blackbox.ai
set ANTHROPIC_AUTH_TOKEN=%BLACKBOX_API_KEY%
set ANTHROPIC_MODEL=blackboxai/deepseek/deepseek-chat:free
echo  ✅ Configurado: Blackbox Proxy + DeepSeek Chat
echo  💰 Custo: Totalmente gratuito e ilimitado
echo  ⚡ Performance: Boa para tarefas gerais
goto LAUNCH

:NATIVE
cls
echo.
echo  ╔════════════════════════════════════════════════════════════╗
echo  ║    🔵 ANTHROPIC NATIVE - CLAUDE 3.5 SONNET               ║
echo  ╚════════════════════════════════════════════════════════════╝
echo.
set ANTHROPIC_BASE_URL=https://api.anthropic.com
set ANTHROPIC_MODEL=claude-3-5-sonnet-latest
echo  ✅ Configurado: Anthropic API Nativa
echo  💰 Custo: Pago - requer API key válida
echo  ⚡ Performance: Máxima (oficial)
echo  ⚠️  Verifique se ANTHROPIC_API_KEY está no .env
goto LAUNCH

:OPENROUTER
cls
echo.
echo  ╔════════════════════════════════════════════════════════════╗
echo  ║    🔧 OPENROUTER - MÚLTIPLOS MODELOS                     ║
echo  ╚════════════════════════════════════════════════════════════╝
echo.
echo  Modelos disponíveis:
echo  [1] Claude 3.5 Sonnet
echo  [2] GPT-4 Turbo
echo  [3] Gemini Pro
echo  [4] Llama 3.1 70B
echo  [0] Voltar
echo.
set /p or_choice="Escolha o modelo: "

if "%or_choice%"=="1" (
    set ANTHROPIC_BASE_URL=https://openrouter.ai/api/v1
    set ANTHROPIC_AUTH_TOKEN=%OPENROUTER_API_KEY%
    set ANTHROPIC_MODEL=anthropic/claude-3.5-sonnet
    echo  ✅ OpenRouter: Claude 3.5 Sonnet
    goto LAUNCH
)
if "%or_choice%"=="2" (
    set ANTHROPIC_BASE_URL=https://openrouter.ai/api/v1
    set ANTHROPIC_AUTH_TOKEN=%OPENROUTER_API_KEY%
    set ANTHROPIC_MODEL=openai/gpt-4-turbo
    echo  ✅ OpenRouter: GPT-4 Turbo
    goto LAUNCH
)
if "%or_choice%"=="3" (
    set ANTHROPIC_BASE_URL=https://openrouter.ai/api/v1
    set ANTHROPIC_AUTH_TOKEN=%OPENROUTER_API_KEY%
    set ANTHROPIC_MODEL=google/gemini-pro
    echo  ✅ OpenRouter: Gemini Pro
    goto LAUNCH
)
if "%or_choice%"=="4" (
    set ANTHROPIC_BASE_URL=https://openrouter.ai/api/v1
    set ANTHROPIC_AUTH_TOKEN=%OPENROUTER_API_KEY%
    set ANTHROPIC_MODEL=meta-llama/llama-3.1-70b-instruct
    echo  ✅ OpenRouter: Llama 3.1 70B
    goto LAUNCH
)
if "%or_choice%"=="0" goto MENU
goto OPENROUTER

:SHOW_CONFIG
cls
echo.
echo  ╔════════════════════════════════════════════════════════════╗
echo  ║         CONFIGURAÇÃO ATUAL                                ║
echo  ╚════════════════════════════════════════════════════════════╝
echo.
echo  ANTHROPIC_BASE_URL: %ANTHROPIC_BASE_URL%
echo  ANTHROPIC_MODEL:    %ANTHROPIC_MODEL%
echo  ANTHROPIC_AUTH_TOKEN: %ANTHROPIC_AUTH_TOKEN:~0,20%...
echo.
echo  Arquivo .env: C:\dev\ai-projects\nexus-construct\config\.env
echo.
pause
goto MENU

:EDIT_ENV
cls
echo.
echo  ╔════════════════════════════════════════════════════════════╗
echo  ║         EDITAR ARQUIVO .ENV                               ║
echo  ╚════════════════════════════════════════════════════════════╝
echo.
echo  Abrindo .env no editor...
echo.
start code "C:\dev\ai-projects\nexus-construct\config\.env"
pause
goto MENU

:LAUNCH
if not defined ANTHROPIC_AUTH_TOKEN if not "%ANTHROPIC_BASE_URL%"=="https://api.anthropic.com" (
    echo.
    echo  ⚠️  Chave não encontrada. Defina BLACKBOX_API_KEY ou OPENROUTER_API_KEY
    echo      nas variáveis de ambiente do Windows - ex.: setx OPENROUTER_API_KEY sua-chave
    echo.
    pause
    goto MENU
)
echo.
echo  ═══════════════════════════════════════════════════════════
echo.
set /p launch="Deseja iniciar o Claude agora? (S/N): "
if /i "%launch%"=="S" (
    echo.
    echo  🚀 Iniciando Claude...
    echo.
    claude
) else (
    echo.
    echo  ℹ️  Variáveis de ambiente configuradas para esta sessão
    echo  💡 Execute 'claude' manualmente para iniciar
    echo.
    pause
    goto MENU
)
goto END

:END
echo.
echo  👋 Até logo!
echo.
endlocal
exit /b 0
