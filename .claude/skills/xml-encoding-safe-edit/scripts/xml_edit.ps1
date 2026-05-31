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
        Write-Host "[DUP]  count=$cnt`: '$str'"
        return $false
    } else {
        Ok "count=  1: '$str'"
        return $true
    }
}

# ── 多条修改模式（--Edits）────────────────────────────────────────────────────
if ($Edits -ne "") {
    if (-not (Test-Path $Edits)) { Fail "edits 文件不存在: $Edits" }
    $editList = Get-Content $Edits -Raw | ConvertFrom-Json

    $allOk = $true
    foreach ($edit in $editList) {
        if (-not (Check-Anchor $edit.old $content)) { $allOk = $false }
    }

    if ($Count) {
        if ($allOk) {
            Write-Host ""
            Ok "All $($editList.Count) anchor(s) appear exactly once -- safe to edit."
        }
        exit 0
    }
    if (-not $allOk) { Fail "预检失败，请先修正锚点后重试" }
    Ok "preflight: $($editList.Count) anchor(s) each occur exactly once"

    $newContent = $content
    $i = 0
    foreach ($edit in $editList) {
        $i++
        $oldBytes = $enc.GetByteCount($edit.old)
        $newBytes = $enc.GetByteCount($edit.new)
        $newContent = $newContent.Replace($edit.old, $edit.new)
        Ok "edit #${i}: ${oldBytes}B -> ${newBytes}B"
    }
    $content = $newContent

# ── 单条修改模式（-Old / -New）──────────────────────────────────────────────
} elseif ($Old -ne "") {
    if ($New -eq "" -and -not $Count) { Fail "-New 必填（非 -Count 模式）" }

    if ($Count) {
        $ok = Check-Anchor $Old $content
        if ($ok) {
            Write-Host ""
            Ok "All 1 anchor(s) appear exactly once -- safe to edit."
        }
        exit 0
    }

    if (-not (Check-Anchor $Old $content)) { Fail "预检失败" }
    Ok "preflight: 1 anchor(s) each occur exactly once"

    $oldBytes = $enc.GetByteCount($Old)
    $newBytes = $enc.GetByteCount($New)
    $content  = $content.Replace($Old, $New)
    Ok "edit #1: ${oldBytes}B -> ${newBytes}B"

} else {
    Write-Host @"
用法（只读）:
  xml_edit.ps1 -File FILE -Search KEYWORD [-Before N] [-After N]
  xml_edit.ps1 -File FILE -ListProcs

用法（单条修改）:
  xml_edit.ps1 -File FILE -Old "旧文本" -New "新文本" [-Count|-DryRun]

用法（多条修改）:
  xml_edit.ps1 -File FILE -Edits edits.json [-Count|-DryRun]
"@
    exit 1
}

# ── XML 校验 ─────────────────────────────────────────────────────────────────
if (-not $NoValidate) {
    # 临时把 encoding 声明改为 UTF-8，供 .NET XML 解析器识别
    $contentForValidation = [regex]::Replace(
        $content,
        'encoding="[^"]*"',
        'encoding="UTF-8"',
        [System.Text.RegularExpressions.RegexOptions]::IgnoreCase
    )
    try {
        $xmlDoc = New-Object System.Xml.XmlDocument
        $xmlDoc.LoadXml($contentForValidation)
        Ok "xmllint: XML OK"
    } catch {
        Fail "XML 校验失败（结构损坏），已中止: $_"
    }
}

# ── dry-run 到此结束 ─────────────────────────────────────────────────────────
if ($DryRun) {
    $origSize = $rawBytes.Length
    $newSize  = $enc.GetByteCount($content)
    Info "mode:     DRY RUN (original file will NOT be modified)"
    Info "would write: ${origSize}B -> ${newSize}B"
    Done "dry run: edit(s) would apply successfully"
    exit 0
}

# ── 备份 ──────────────────────────────────────────────────────────────────────
$bak = "$File.bak"
if (Test-Path $bak) {
    $bak = "$File.bak.$(Get-Date -Format 'yyyyMMdd-HHmmss')"
}
Copy-Item $File $bak
Info "backup:   $bak"

# ── 编码回写原格式 ────────────────────────────────────────────────────────────
$origSize = $rawBytes.Length
try {
    $outBytes = $enc.GetBytes($content)
    [System.IO.File]::WriteAllBytes($File, $outBytes)
    $newSize = $outBytes.Length
    Info "written:  ${origSize}B -> ${newSize}B"
} catch {
    Copy-Item $bak $File -Force
    Remove-Item $bak -ErrorAction SilentlyContinue
    Fail "写入失败，原文件已恢复: $_"
}

if (-not $KeepBackup) {
    Remove-Item $bak -ErrorAction SilentlyContinue
    Info "backup removed (success)"
}

Done "1 edit(s) applied successfully"
