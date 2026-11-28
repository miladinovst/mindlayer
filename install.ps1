<#
.SYNOPSIS
  MindLayer One-Command Installer for Windows PowerShell.
.EXAMPLE
  irm https://raw.githubusercontent.com/miladinovst/mindlayer/main/install.ps1 | iex
.EXAMPLE
  .\install.ps1 -Global -Agent claude -Skill change-review
#>
param(
  [switch]$Global,
  [ValidateSet("agents", "claude", "cursor", "copilot", "gemini", "codex", "opencode", "windsurf")]
  [string]$Agent = "agents",
  [string]$Skill = "all",
  [string]$Ref = "main"
)

$ErrorActionPreference = "Stop"

if ($Skill -ne "all" -and $Skill -notmatch '^[a-z0-9-]+$') {
  throw "Invalid skill name: '$Skill'"
}

$TargetDir = if ($Global) {
  switch ($Agent) {
    "agents"   { Join-Path $HOME ".agents\skills" }
    "claude"   { Join-Path $HOME ".claude\skills" }
    "cursor"   { Join-Path $HOME ".cursor\skills" }
    "copilot"  { Join-Path $HOME ".copilot\skills" }
    "gemini"   { Join-Path $HOME ".gemini\skills" }
    "codex"    { Join-Path $HOME ".codex\skills" }
    "opencode" { Join-Path $HOME ".config\opencode\skills" }
    "windsurf" { Join-Path $HOME ".codeium\windsurf\skills" }
  }
} else {
  switch ($Agent) {
    "agents"   { ".agents\skills" }
    "claude"   { ".claude\skills" }
    "cursor"   { ".cursor\skills" }
    "copilot"  { ".github\skills" }
    "gemini"   { ".gemini\skills" }
    "codex"    { ".codex\skills" }
    "opencode" { ".opencode\skills" }
    "windsurf" { ".windsurf\skills" }
  }
}

$TmpRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("mindlayer-install-" + [Guid]::NewGuid().ToString("N"))
$ZipFile = Join-Path $TmpRoot "mindlayer.zip"

try {
  New-Item -ItemType Directory -Force -Path $TmpRoot | Out-Null
  Write-Host "Installing MindLayer ($Skill) -> $TargetDir ..." -ForegroundColor Cyan
  Invoke-WebRequest -Uri "https://github.com/miladinovst/mindlayer/archive/refs/heads/$Ref.zip" -OutFile $ZipFile
  Expand-Archive -Path $ZipFile -DestinationPath $TmpRoot -Force

  $SrcRoot = Join-Path $TmpRoot "mindlayer-$Ref\skills"
  New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null

  if ($Skill -eq "all") {
    $SkillDirs = Get-ChildItem -Path $SrcRoot -Directory | Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") }
    foreach ($Dir in $SkillDirs) {
      $Dest = Join-Path $TargetDir $Dir.Name
      if (Test-Path $Dest) { Remove-Item -Recurse -Force $Dest }
      Copy-Item -Recurse -Force $Dir.FullName $Dest
    }
    Write-Host "Installed $($SkillDirs.Count) MindLayer skills into $TargetDir" -ForegroundColor Green
  } else {
    $SrcSkill = Join-Path $SrcRoot $Skill
    if (-not (Test-Path (Join-Path $SrcSkill "SKILL.md"))) {
      throw "Skill '$Skill' not found in MindLayer."
    }
    $Dest = Join-Path $TargetDir $Skill
    if (Test-Path $Dest) { Remove-Item -Recurse -Force $Dest }
    Copy-Item -Recurse -Force $SrcSkill $Dest
    Write-Host "Installed MindLayer skill '$Skill' into $Dest" -ForegroundColor Green
  }

  Write-Host ""
  Write-Host 'Ready! Open your repo in your AI coding agent and ask:' -ForegroundColor White
  Write-Host '  "Review my current diff and tell me what could break before I ship to Azure."' -ForegroundColor Gray
} finally {
  if (Test-Path $TmpRoot) { Remove-Item -Recurse -Force $TmpRoot }
}
