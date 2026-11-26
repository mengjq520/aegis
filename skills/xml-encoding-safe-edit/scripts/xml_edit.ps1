# xml_edit.ps1 - Encoding-safe XML editor (Windows / PowerShell Core)
# 工作原理：ReadAllBytes 读原始字节 -> .NET Encoding 解码 -> 字符串替换 -> 重新编码写回
# 依赖：PowerShell 5.1+（Windows 自带）或 PowerShell Core 7+（跨平台）
# 无需安装任何第三方工具；内置 XML 验证（System.Xml.XmlDocument）

[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$File,
    [string]$Old       = "",
    [string]$New       = "",
    [string]$Edits     = "",
    [string]$Search    = "",
    [switch]$ListProcs,
    [int]$Before       = 2,
    [int]$After        = 2,
    [switch]$Count,
    [switch]$DryRun,
    [switch]$NoValidate,
    [switch]$KeepBackup
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Info  ($msg) { Write-Host "[INFO] $msg" }
function Ok    ($msg) { Write-Host "[OK]   $msg" }
function Done  ($msg) { Write-Host "[DONE] $msg" }
function Warn  ($msg) { Write-Host "[WARN] $msg" }
function Fail  ($msg) { Write-Error "[ERROR] $msg"; exit 1 }

# ── 文件存在检查 ──────────────────────────────────────────────────────────────
if (-not (Test-Path $File)) { Fail "文件不存在: $File" }
$File = (Resolve-Path $File).Path

# ── 读取原始字节，检测编码 ────────────────────────────────────────────────────
$rawBytes = [System.IO.File]::ReadAllBytes($File)

# XML 声明始终是 ASCII 兼容的，取前 200 字节提取 encoding
$asciiHead = [System.Text.Encoding]::ASCII.GetString($rawBytes[0..[Math]::Min(199, $rawBytes.Length - 1)])
$encName = "UTF-8"
if ($asciiHead -match 'encoding="([^"]+)"') {
    $encName = $Matches[1]
}

try {
    $enc = [System.Text.Encoding]::GetEncoding($encName)
} catch {
    Fail "不支持的编码: $encName"
}

Info "file:     $File"
Info "encoding: $($encName.ToLower())"

# 解码为字符串
$content = $enc.GetString($rawBytes)

# ── 只读：列出 Proc ───────────────────────────────────────────────────────────
if ($ListProcs) {
    $lineNum = 0
    foreach ($line in $content -split "`n") {
        $lineNum++
        if ($line -match 'Proc\s+ID="([^"]+)"') {
            "line {0,-6} {1}" -f $lineNum, $Matches[1]
        }
    }
    exit 0
}

# ── 只读：搜索关键字 ──────────────────────────────────────────────────────────
if ($Search -ne "") {
    $lines = $content -split "`n"
    for ($i = 0; $i -lt $lines.Length; $i++) {
        if ($lines[$i] -match [regex]::Escape($Search)) {
            $start = [Math]::Max(0, $i - $Before)
            $end   = [Math]::Min($lines.Length - 1, $i + $After)
            for ($j = $start; $j -le $end; $j++) {
                $marker = if ($j -eq $i) { " > " } else { "   " }
                "{0}{1,3}: {2}" -f $marker, ($j + 1), $lines[$j]
            }
            Write-Host ""
        }
    }
    exit 0
}

# ── 工具：统计精确出现次数 ────────────────────────────────────────────────────
function Count-Str([string]$str, [string]$text) {
    $count = 0
    $idx   = 0
    while (($pos = $text.IndexOf($str, $idx, [System.StringComparison]::Ordinal)) -ge 0) {
        $count++
        $idx = $pos + $str.Length
    }
    return $count
}

# ── 工具：预检单条锚点 ────────────────────────────────────────────────────────
function Check-Anchor([string]$str, [string]$text) {
    $cnt = Count-Str $str $text
    if ($cnt -eq 0) {
        Write-Host "[MISS] count=0: '$str'"
        return $false
    } elseif ($cnt -gt 1) {
        Write-Host "[DUP]  count=$cnt: '$str'"
        return $false
    } else {
        Ok "count=  1: '$str'"
        return $true
    }
}

# ── 工具：就地精确替换 ────────────────────────────────────────────────────────
function Replace-Str([string]$old, [string]$new, [string]$text) {
    $idx = $text.IndexOf($old, [System.StringComparison]::Ordinal)
    if ($idx -lt 0) { Fail "替换时未找到锚点: $old" }
    return $text.Substring(0, $idx) + $new + $text.Substring($idx + $old.Length)
}

# ── 多条修改模式（-Edits）─────────────────────────────────────────────────────
if ($Edits -ne "") {
    if (-not (Test-Path $Edits)) { Fail "edits 文件不存在: $Edits" }
    $editsJson = Get-Content $Edits -Raw -Encoding UTF8 | ConvertFrom-Json

    $allOk = $true
    foreach ($item in $editsJson) {
        if (-not (Check-Anchor $item.old $content)) { $allOk = $false }
    }

    if ($Count) {
        if ($allOk) { Write-Host ""; Ok "All $($editsJson.Count) anchor(s) appear exactly once -- safe to edit." }
        exit 0
    }

    if (-not $allOk) { Fail "预检失败，请先修正锚点后重试" }
    Ok "preflight: $($editsJson.Count) anchor(s) each occur exactly once"

    $step = 0
    foreach ($item in $editsJson) {
        $step++
        $oldBytes = [System.Text.Encoding]::UTF8.GetByteCount($item.old)
        $newBytes = [System.Text.Encoding]::UTF8.GetByteCount($item.new)
        $content  = Replace-Str $item.old $item.new $content
        Ok "edit #$step`: ${oldBytes}B -> ${newBytes}B"
    }

# ── 单条修改模式（-Old / -New）────────────────────────────────────────────────
} elseif ($Old -ne "") {
    if ($New -eq "" -and -not $Count) { Fail "-New 必填（非 -Count 模式）" }

    if ($Count) {
        Check-Anchor $Old $content | Out-Null
        $cnt = Count-Str $Old $content
        if ($cnt -eq 1) { Write-Host ""; Ok "All 1 anchor(s) appear exactly once -- safe to edit." }
        exit 0
    }

    if (-not (Check-Anchor $Old $content)) { Fail "预检失败" }
    Ok "preflight: 1 anchor(s) each occur exactly once"

    $oldBytes = [System.Text.Encoding]::UTF8.GetByteCount($Old)
    $newBytes = [System.Text.Encoding]::UTF8.GetByteCount($New)
    $content  = Replace-Str $Old $New $content
    Ok "edit #1: ${oldBytes}B -> ${newBytes}B"

} else {
    Fail "必须提供 -Old/-New 或 -Edits 或 -Search 或 -ListProcs"
}

# ── XML 校验 ──────────────────────────────────────────────────────────────────
if (-not $NoValidate) {
    try {
        $xmlDoc = New-Object System.Xml.XmlDocument
        $xmlDoc.LoadXml($content)
        Ok "xmldoc: XML OK"
    } catch {
        Fail "XML 校验失败: $_"
    }
}

# ── DryRun 退出 ───────────────────────────────────────────────────────────────
if ($DryRun) {
    $newBytes = $enc.GetBytes($content)
    Info "mode:     DRY RUN (original file will NOT be modified)"
    Info "would write: $($rawBytes.Length)B -> $($newBytes.Length)B"
    Done "dry run: edit(s) would apply successfully"
    exit 0
}

# ── 备份与写回 ────────────────────────────────────────────────────────────────
$bak = "$File.bak"
if (Test-Path $bak) {
    $bak = "$File.bak.$(Get-Date -Format 'yyyyMMdd-HHmmss')"
}
[System.IO.File]::Copy($File, $bak)
Info "backup:   $bak"

try {
    $outBytes = $enc.GetBytes($content)
    [System.IO.File]::WriteAllBytes($File, $outBytes)
    Info "written:  $($rawBytes.Length)B -> $($outBytes.Length)B"

    if (-not $KeepBackup) {
        Remove-Item $bak -Force
        Info "backup removed (success)"
    }
    Done "1 edit(s) applied successfully"
} catch {
    [System.IO.File]::Copy($bak, $File, $true)
    Remove-Item $bak -Force
    Fail "写回失败，原文件已恢复: $_"
}
