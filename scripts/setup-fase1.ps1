#!/usr/bin/env pwsh
# ═══════════════════════════════════════════════════════════════
# NEXUS CONSTRUCT - SETUP FASE 1: AMBIENTE BASE
# ═══════════════════════════════════════════════════════════════

Write-Host "`n╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║     NEXUS CONSTRUCT - FASE 1: AMBIENTE BASE              ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

$ErrorActionPreference = "Stop"

# Verificar Docker
Write-Host "🔍 Verificando Docker..." -ForegroundColor Yellow
try {
    docker --version | Out-Null
    Write-Host "✅ Docker encontrado" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker não encontrado. Instale Docker Desktop primeiro." -ForegroundColor Red
    exit 1
}

# Verificar Ollama
Write-Host "`n🔍 Verificando Ollama..." -ForegroundColor Yellow
try {
    ollama --version | Out-Null
    Write-Host "✅ Ollama encontrado" -ForegroundColor Green
} catch {
    Write-Host "❌ Ollama não encontrado. Instale Ollama primeiro." -ForegroundColor Red
    exit 1
}

# Baixar modelos Ollama
Write-Host "`n📥 Baixando modelos Ollama (pode demorar 30-60min)..." -ForegroundColor Yellow
$models = @("mistral:7b", "deepseek-coder:6.7b", "qwen2.5:7b", "phi3:mini")

foreach ($model in $models) {
    Write-Host "  → Baixando $model..." -ForegroundColor Cyan
    try {
        ollama pull $model
        Write-Host "  ✅ $model baixado" -ForegroundColor Green
    } catch {
        Write-Host "  ⚠️  Erro ao baixar $model - continuando..." -ForegroundColor Yellow
    }
}

# Subir serviços Docker
Write-Host "`n🚀 Subindo serviços Docker..." -ForegroundColor Yellow
Set-Location (Join-Path $PSScriptRoot "..")

try {
    docker compose -f infra/docker-compose.yml up -d
    Write-Host "✅ Serviços Docker iniciados" -ForegroundColor Green
} catch {
    Write-Host "❌ Erro ao subir serviços Docker" -ForegroundColor Red
    exit 1
}

# Aguardar serviços ficarem prontos
Write-Host "`n⏳ Aguardando serviços ficarem prontos..." -ForegroundColor Yellow
Start-Sleep -Seconds 30

# Verificar serviços
Write-Host "`n🔍 Verificando serviços..." -ForegroundColor Yellow

$services = @(
    @{Name="Qdrant"; URL="http://localhost:6333/health"; Port=6333},
    @{Name="Redis"; URL="redis://localhost:6379"; Port=6379},
    @{Name="Langfuse"; URL="http://localhost:3000"; Port=3000},
    @{Name="n8n"; URL="http://localhost:5678"; Port=5678},
    @{Name="LiteLLM"; URL="http://localhost:4000/health"; Port=4000},
    @{Name="Grafana"; URL="http://localhost:3001"; Port=3001}
)

foreach ($service in $services) {
    try {
        if ($service.Name -eq "Redis") {
            # Redis precisa de teste diferente
            $null = Test-NetConnection -ComputerName localhost -Port $service.Port -WarningAction SilentlyContinue -ErrorAction Stop
            Write-Host "  ✅ $($service.Name) - porta $($service.Port) aberta" -ForegroundColor Green
        } else {
            $response = Invoke-WebRequest -Uri $service.URL -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
            Write-Host "  ✅ $($service.Name) - $($service.URL)" -ForegroundColor Green
        }
    } catch {
        Write-Host "  ⚠️  $($service.Name) - verificação falhou (pode estar inicializando)" -ForegroundColor Yellow
    }
}

# Resumo
Write-Host "`n═══════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "✅ FASE 1 CONCLUÍDA" -ForegroundColor Green
Write-Host "═══════════════════════════════════════════════════════════" -ForegroundColor Cyan

Write-Host "`n📋 Serviços disponíveis:" -ForegroundColor Yellow
Write-Host "  • Qdrant:    http://localhost:6333" -ForegroundColor Cyan
Write-Host "  • Redis:     localhost:6379" -ForegroundColor Cyan
Write-Host "  • Langfuse:  http://localhost:3000" -ForegroundColor Cyan
Write-Host "  • n8n:       http://localhost:5678 (login: see N8N_BASIC_AUTH_* in .env)" -ForegroundColor Cyan
Write-Host "  • LiteLLM:   http://localhost:4000" -ForegroundColor Cyan
Write-Host "  • Grafana:   http://localhost:3001 (login: see GRAFANA_ADMIN_* in .env)" -ForegroundColor Cyan

Write-Host "`n📝 Modelos Ollama instalados:" -ForegroundColor Yellow
ollama list

Write-Host "`n⏭️  Próximo passo: FASE 2 - Criar primeiro agente (Story)" -ForegroundColor Yellow
Write-Host ""
