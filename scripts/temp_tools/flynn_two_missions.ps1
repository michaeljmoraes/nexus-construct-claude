$ErrorActionPreference = 'Stop'

function Wait-FlynnIdle {
    for ($i = 0; $i -lt 60; $i++) {
        try {
            $health = Invoke-RestMethod -Uri 'http://localhost:8090/health' -Method Get -TimeoutSec 5
            if (-not $health.em_execucao) {
                return
            }
        }
        catch {
            Start-Sleep -Seconds 2
            continue
        }
        Start-Sleep -Seconds 2
    }
    throw 'Flynn did not become idle in time.'
}

function Invoke-Missao([string]$descricao) {
    $payload = @{ descricao = $descricao; auto_executar = $true } | ConvertTo-Json
    return Invoke-RestMethod -Uri 'http://localhost:8090/missao' -Method Post -ContentType 'application/json' -Body $payload -TimeoutSec 180
}

Wait-FlynnIdle
$det = Invoke-Missao 'verificar saude dos servicos'
Wait-FlynnIdle
$cog = Invoke-Missao 'propor uma estrategia de evolucao do Flynn comparando caching local, Obsidian e Qdrant, com recomendacao final e justificativa de tradeoffs'

$summary = @(
    'DET|' + $det.missao_id + '|' + $det.classificacao.mission_class + '|' + $det.classificacao.llm_required + '|' + $det.status + '|' + $det.execucao.status + '|' + $det.execucao.tipo,
    'COG|' + $cog.missao_id + '|' + $cog.classificacao.mission_class + '|' + $cog.classificacao.llm_required + '|' + $cog.status + '|' + $cog.execucao.status + '|' + $cog.execucao.tipo
) -join "`n"

Set-Content -Path (Join-Path $PSScriptRoot 'flynn_two_missions_summary.txt') -Value $summary -Encoding utf8
Write-Output 'ok'
