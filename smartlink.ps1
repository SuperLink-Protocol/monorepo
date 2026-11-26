<#
.SYNOPSIS
  SMART-LINK C++17 Launcher & Build Script (Windows — Cluster Transfer Ready!)
  Supports BOTH MSVC (Visual Studio) and MinGW (g++), auto-syncs all 3 firmwares
  (esp32_node, uno_node, nodemcu_hq), auto-detects Arduino Uno COM port, and
  automatically bridges to NodeMCU-HQ (192.168.4.1 / 192.168.4.255).
.EXAMPLE
  .\smartlink.ps1 build
  .\smartlink.ps1 test
  .\smartlink.ps1 hq
  .\smartlink.ps1 hq -Serial COM5 -FmRx
#>
param(
  [Parameter(Position = 0)]
  [ValidateSet("sync", "build", "test", "hq", "relay", "ports")]
  [string]$Command = "hq",

  [string]$Name = "Laptop-HQ",
  [int]$Id = 4,
  [int]$Port = 5050,
  [int]$Baud = 38400,
  [string[]]$Serial = @(),
  [string[]]$Peer = @("192.168.4.1", "192.168.4.255"),
  [switch]$FmRx,
  [switch]$NoFmTx,
  [switch]$LogVerbose
)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$CoreSrc = Join-Path $Root "firmware\common\smartlink_core.h"
$ExeMsvc  = Join-Path $Root "engine\build\Release\smartlink.exe"
$ExeMingw = Join-Path $Root "engine\build\smartlink.exe"

function Get-EngineExe {
  if (Test-Path $ExeMsvc)  { return $ExeMsvc }
  if (Test-Path $ExeMingw) { return $ExeMingw }
  return $null
}

function Sync-CoreHeader {
  foreach ($dir in @("firmware\esp32_node", "firmware\uno_node", "firmware\nodemcu_hq")) {
    $dstDir = Join-Path $Root $dir
    if (Test-Path $dstDir) {
      Copy-Item -Path $CoreSrc -Destination (Join-Path $dstDir "smartlink_core.h") -Force
      Write-Host "[SYNC] Copied smartlink_core.h -> $dir" -ForegroundColor Green
    }
  }
}

function Build-Engine {
  Sync-CoreHeader
  $srcDir = Join-Path $Root "engine"
  $bldDir = Join-Path $Root "engine\build"
  if (-not (Test-Path $bldDir)) { New-Item -ItemType Directory -Path $bldDir | Out-Null }

  # Path 1: Visual Studio MSVC + CMake
  $vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
  if (Test-Path $vswhere) {
    $vsPath = & $vswhere -latest -products * -property installationPath
    $vcvars = Join-Path $vsPath "VC\Auxiliary\Build\vcvars64.bat"
    if (Test-Path $vcvars) {
      Write-Host "[BUILD] Compiling with MSVC + CMake..." -ForegroundColor Cyan
      cmd /c "`"$vcvars`" >nul && cmake -S `"$srcDir`" -B `"$bldDir`" && cmake --build `"$bldDir`" --config Release"
      if ($LASTEXITCODE -eq 0 -and (Test-Path $ExeMsvc)) {
        Write-Host "[BUILD] Ready: $ExeMsvc" -ForegroundColor Green
        return
      }
    }
  }

  # Path 2: Fallback to MinGW g++ (no Visual Studio needed!)
  if (Get-Command g++ -ErrorAction SilentlyContinue) {
    Write-Host "[BUILD] Compiling directly with MinGW g++..." -ForegroundColor Cyan
    $cppFiles = Get-ChildItem -Path (Join-Path $srcDir "src") -Filter "*.cpp" | ForEach-Object { $_.FullName }
    & g++ -std=c++17 -O2 -I (Join-Path $Root "firmware\common") -I (Join-Path $srcDir "src") @cppFiles -o $ExeMingw -lws2_32 -lwinmm
    if ($LASTEXITCODE -eq 0 -and (Test-Path $ExeMingw)) {
      Write-Host "[BUILD] Ready: $ExeMingw" -ForegroundColor Green
      return
    }
  }

  throw "Could not build smartlink.exe! Install Visual Studio Build Tools (C++ & CMake) OR MinGW-w64 (winget install BrechtSanders.WinLibs.POSIX.UCRT)."
}

function Find-UnoComPort {
  try {
    $devs = Get-CimInstance Win32_PnPEntity -ErrorAction SilentlyContinue |
      Where-Object { $_.Name -match "\(COM(\d+)\)" }
    foreach ($d in $devs) {
      if ($d.Name -match "Arduino|CH340|CP210|USB Serial" -and $d.Name -match "\((COM\d+)\)") {
        return $Matches[1]
      }
    }
  } catch {}
  $ports = [System.IO.Ports.SerialPort]::GetPortNames()
  if ($ports.Count -gt 0) { return $ports[0] }
  return $null
}

switch ($Command) {
  "sync" {
    Sync-CoreHeader
  }
  "build" {
    Build-Engine
  }
  "test" {
    $exe = Get-EngineExe
    if (-not $exe) { Build-Engine; $exe = Get-EngineExe }
    & $exe --self-test
  }
  "ports" {
    Write-Host "Available COM Ports:" -ForegroundColor Cyan
    [System.IO.Ports.SerialPort]::GetPortNames() | ForEach-Object { Write-Host "  $_" }
  }
  default {
    $exe = Get-EngineExe
    if (-not $exe) { Build-Engine; $exe = Get-EngineExe }
    $role = if ($Command -eq "relay") { "relay" } else { "hq" }

    # Auto-detect Arduino Uno COM port if user didn't pass -Serial
    if ($Serial.Count -eq 0) {
      $autoCom = Find-UnoComPort
      if ($autoCom) {
        Write-Host "[AUTO] Detected serial board on $autoCom @ $Baud baud" -ForegroundColor Yellow
        $Serial = @($autoCom)
      }
    }

    $argsList = @("--role", $role, "--name", $Name, "--id", $Id, "--port", $Port, "--baud", $Baud)
    foreach ($s in $Serial) { $argsList += @("--serial", $s) }
    foreach ($p in $Peer)   { $argsList += @("--peer", $p) }
    if ($FmRx)       { $argsList += "--fm-rx" }
    if ($NoFmTx)     { $argsList += "--no-fm-tx" }
    if ($LogVerbose) { $argsList += "--verbose" }

    Write-Host "[SMART-LINK] Launching HQ Engine -> Peers: $($Peer -join ', ')" -ForegroundColor Green
    & $exe @argsList
  }
}
