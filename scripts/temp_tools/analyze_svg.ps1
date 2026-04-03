param(
    [Parameter(Mandatory=$true)]
    [string]$SvgPath,
    [string]$OutPath = "docs/reports/nexus_implementation_detailed-analysis.md"
)

$ErrorActionPreference = "Stop"

function Normalize-Text([string]$value) {
    if ([string]::IsNullOrWhiteSpace($value)) { return $null }
    $decoded = [System.Net.WebUtility]::HtmlDecode($value)
    $normalized = ($decoded -replace "\s+", " ").Trim()
    if ($normalized.Length -lt 3) { return $null }
    if ($normalized -match "^[\d\s\-:#{}.;,]+$") { return $null }
    return $normalized
}

if (-not (Test-Path $SvgPath)) {
    throw "SVG não encontrado: $SvgPath"
}

$raw = Get-Content -Raw -Path $SvgPath -Encoding UTF8
$texts = New-Object System.Collections.Generic.List[string]

try {
    [xml]$xml = $raw
    $nodes = $xml.SelectNodes("//*[local-name()='text' or local-name()='tspan' or local-name()='title' or local-name()='desc']")
    foreach ($n in $nodes) {
        $v = Normalize-Text $n.InnerText
        if ($v) { $texts.Add($v) }
    }
} catch {
}

$regexMatches = [regex]::Matches($raw, ">([^<>]{3,})<")
foreach ($m in $regexMatches) {
    $v = Normalize-Text $m.Groups[1].Value
    if ($v) { $texts.Add($v) }
}

$unique = $texts | Sort-Object -Unique

$keywords = @("compose", "docker", "porta", "port", "agent", "agente", "core", "system", "world", "onboarding", "biblioteca", "smith", "pentest", "vila", "business", "security", "roadmap", "fase")
$tagged = foreach ($line in $unique) {
    $hits = @()
    foreach ($k in $keywords) {
        if ($line.ToLower().Contains($k)) { $hits += $k }
    }
    if ($hits.Count -gt 0) {
        [PSCustomObject]@{ Text = $line; Tags = ($hits | Sort-Object -Unique) -join ", " }
    }
}

$topLines = $unique | Select-Object -First 200
$topTagged = $tagged | Select-Object -First 120

$report = @()
$report += "# Analise SVG - nexus_implementation_detailed"
$report += ""
$report += "- Arquivo: $SvgPath"
$report += "- Total de strings extraídas (únicas): $($unique.Count)"
$report += "- Strings com palavras-chave arquiteturais: $($tagged.Count)"
$report += "- Gerado em: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
$report += ""
$report += "## Strings-chave (amostra)"
$report += ""
foreach ($item in $topTagged) {
    $report += "- [$($item.Tags)] $($item.Text)"
}
$report += ""
$report += "## Amostra geral de conteúdo textual"
$report += ""
foreach ($line in $topLines) {
    $report += "- $line"
}

$outFull = if ([System.IO.Path]::IsPathRooted($OutPath)) { $OutPath } else { Join-Path (Get-Location) $OutPath }
$outDir = Split-Path -Parent $outFull
if (-not (Test-Path $outDir)) { New-Item -ItemType Directory -Path $outDir -Force | Out-Null }

$report -join "`r`n" | Set-Content -Path $outFull -Encoding UTF8
Write-Output "Relatório gerado em: $outFull"
