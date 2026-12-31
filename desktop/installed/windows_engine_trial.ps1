# Build farm: the compiled module of the route engine the Windows installer lays, LOADED on an x86_64 machine of the
# farm (docs/technique/BUILD_FARM.md, sections 11 and 13). One question, asked by the ergonomist on 31 December 2026:
# does the launcher of an installed suite load the module the installer laid, and say so on its console?
#
# THE LIMIT, said first: this trial runs under the account of the machine, which is an ADMINISTRATOR. The x86_64 image
# of GitHub is a Windows Server, and a Windows Server forbids Windows Installer to a standard account (run 52503078324,
# 1625). The trial of the installer AS A PILOT (a standard account made for it: windows_trial.ps1) stays on the only
# Windows 11 image, which is an Arm machine and cannot load an x86_64 module. So this file proves the loading, and
# proves nothing about a standard account: no policy of a machine is changed to pass.
#
# What it does, in order: msiexec /i for this account, silent; the installed files against the list of the build
# (path, size, SHA-256), the three files of the module among them; every network adapter switched off and the tables
# of the machine READ (the launcher never reaches its sites from a machine of GitHub: if the machine still sees a
# network, nothing is loaded or started); the module judged and LOADED where it was laid, by the Python of the image
# (shipped_module.py); lancer.cmd --no-browser, its console in two files, until it writes its line of the route engine or
# 150 s; the launcher stopped (its own tree, by its process number); the adapters switched on again in every case;
# msiexec /x, and what is left.
#
# Windows PowerShell 5.1, no module, nothing downloaded. Nothing a program wrote is run or used as a path: it is shown
# cleaned, after fixed words.
param(
  [Parameter(Mandatory = $true)][string]$Package,
  [Parameter(Mandatory = $true)][string]$Files,
  [Parameter(Mandatory = $true)][string]$Scratch
)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
# it installs for the account of the machine and switches every network adapter off: on a machine of the farm only
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') { Write-Host 'windows_engine_trial: a machine of the build farm only, never a workstation'; exit 2 }
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$facts = Get-Content -Raw -LiteralPath $Files -Encoding UTF8 | ConvertFrom-Json
$system = Join-Path $env:SystemRoot 'System32'
# the line the launcher writes once it has loaded the module, in its own words (tools/route_engine/rust_core.py,
# LINES). This file is ASCII: the one accented letter of the line is read as one or two characters, whatever the
# console wrote it as
$ENGINE_LINE = 'Moteur de route : module compil.{1,2} \(Rust\)\.'
# whether a start fails without that line: $true since the loader reads the folder the installer lays
# (state_roots.route_core and rust_core.py of 31 December 2026); it was $false on the base before them, where the
# loader said, rightly, that the station had no module. Written here and nowhere else: no argument, no variable of the
# job changes it
$ENGINE_JUDGED = $true
$script:code = 0

function Say([string]$text) { Write-Host ''; Write-Host "== $text" }

function Fault([string]$text) { Write-Host "::error::$text"; $script:code = 1 }

function Clean([string]$text) {
  # a line that comes from the machine or from the suite: printable characters only, cut, always after fixed words
  $plain = $text -replace '[^\u0020-\u007E\u00A0-\u00FF]', ''
  if ($plain.Length -gt 300) { $plain.Substring(0, 300) } else { $plain }
}

function Get-ProductCode {
  # the identifier Windows knows the package by, read in the package itself
  $flags = [Reflection.BindingFlags]
  $installer = New-Object -ComObject WindowsInstaller.Installer
  $database = $installer.GetType().InvokeMember('OpenDatabase', $flags::InvokeMethod, $null, $installer, ([object[]]@(([string]$Package), 0)))
  $view = $database.GetType().InvokeMember('OpenView', $flags::InvokeMethod, $null, $database, ([object[]]@("SELECT ``Value`` FROM ``Property`` WHERE ``Property`` = 'ProductCode'")))
  [void]$view.GetType().InvokeMember('Execute', $flags::InvokeMethod, $null, $view, $null)
  $record = $view.GetType().InvokeMember('Fetch', $flags::InvokeMethod, $null, $view, $null)
  $value = [string]$record.GetType().InvokeMember('StringData', $flags::GetProperty, $null, $record, ([object[]]@(1)))
  [void]$view.GetType().InvokeMember('Close', $flags::InvokeMethod, $null, $view, $null)
  if ($value -notmatch '^\{[0-9A-F]{8}(-[0-9A-F]{4}){3}-[0-9A-F]{12}\}$') { throw 'the package does not say its product code' }
  $value
}

function Invoke-Installer([string]$arguments, [string]$name) {
  # msiexec, waited for 15 minutes at most: how it ended, or $null (it is then stopped, and that is a fault)
  $program = Start-Process -FilePath (Join-Path $system 'msiexec.exe') -ArgumentList $arguments -PassThru
  $null = $program.Handle
  if (-not $program.WaitForExit(900000)) {
    & (Join-Path $system 'taskkill.exe') /PID $program.Id /T /F | Out-Null
    Fault "msiexec ($name) did not end in 15 minutes"
    return $null
  }
  $program.WaitForExit()
  $program.ExitCode
}

function Show-End([string]$log) {
  if (-not (Test-Path -LiteralPath $log)) { Write-Host '  msiexec wrote no log'; return }
  foreach ($line in (Get-Content -LiteralPath $log | Select-Object -Last 40)) { Write-Host "  log: $(Clean $line)" }
}

function Compare-Tree([string]$root) {
  # the installed files against the list of the build: path, size and SHA-256 of each
  $want = @{}
  foreach ($file in $facts.files.PSObject.Properties) { $want[$file.Name] = $file.Value }
  $result = @{ missing = @(); changed = @(); extra = @() }
  $seen = @{}
  if (Test-Path -LiteralPath $root) {
    foreach ($item in (Get-ChildItem -LiteralPath $root -Recurse -Force -File)) {
      $rel = $item.FullName.Substring($root.Length + 1).Replace('\', '/')
      $seen[$rel] = $true
      if (-not $want.ContainsKey($rel)) { $result.extra += $rel }
      elseif ($item.Length -ne $want[$rel][0] -or (Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash.ToLower() -ne $want[$rel][1]) { $result.changed += $rel }
    }
  }
  foreach ($rel in $want.Keys) { if (-not $seen.ContainsKey($rel)) { $result.missing += $rel } }
  $result
}

function Show-Tree([string]$root, [string]$when) {
  $tree = Compare-Tree $root
  Write-Host "$when`: $(@($facts.files.PSObject.Properties).Count) files expected; missing $($tree.missing.Count), changed $($tree.changed.Count), not of the package $($tree.extra.Count)"
  foreach ($kind in 'missing', 'changed', 'extra') {
    foreach ($rel in ($tree[$kind] | Sort-Object | Select-Object -First 50)) { Write-Host "  ${kind}: $(Clean $rel)" }
  }
  $tree
}

function Get-Network {
  # what this machine sees of a network, READ in its tables: the adapters that are up, and the addresses and the routes
  # that are not the loopback's own. Nothing is tried: no name is resolved, no connection is opened
  $loop = @(Get-NetIPInterface | Where-Object { $_.InterfaceAlias -like 'Loopback Pseudo-Interface*' } | ForEach-Object { $_.ifIndex })
  $addresses = @(Get-NetIPAddress | Where-Object { $loop -notcontains $_.InterfaceIndex })
  $routes = @(Get-NetRoute | Where-Object { $loop -notcontains $_.InterfaceIndex })
  $up = @(Get-NetAdapter | Where-Object { $_.Status -eq 'Up' })
  Write-Host "loopback interfaces: $($loop.Count); adapters up: $($up.Count); addresses out of the loopback: $($addresses.Count); routes out of the loopback: $($routes.Count)"
  $addresses | Select-Object -First 20 | ForEach-Object { Write-Host "  an address: $(Clean "$($_.InterfaceAlias) $($_.IPAddress)")" }
  $routes | Select-Object -First 20 | ForEach-Object { Write-Host "  a route: $(Clean "$($_.InterfaceAlias) $($_.DestinationPrefix) $($_.NextHop)")" }
  ($loop.Count -gt 0 -and $up.Count -eq 0 -and $addresses.Count -eq 0 -and $routes.Count -eq 0)
}

function Read-Console {
  # what the launcher wrote so far, its two files one after the other
  $lines = @()
  foreach ($part in 'out', 'err') {
    $path = Join-Path $Scratch "engine.$part.txt"
    if (Test-Path -LiteralPath $path) { $lines += @(Get-Content -LiteralPath $path -Encoding UTF8 -ErrorAction SilentlyContinue) }
  }
  , $lines
}

Say 'The machine, and the account of this trial (NOT the standard account of a pilot: the limit of this trial)'
$me = [Security.Principal.WindowsIdentity]::GetCurrent()
$admin = (New-Object Security.Principal.WindowsPrincipal($me)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Write-Host "processor: $(Clean $env:PROCESSOR_ARCHITECTURE); Windows: $(Clean ((Get-CimInstance -ClassName Win32_OperatingSystem).Caption)); the account is an administrator: $admin"
if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { Fault 'this machine is not an x86_64 one: the module of the installer cannot be tried on it'; exit 1 }
if (-not $facts.PSObject.Properties['module'] -or $facts.module.system -ne 'windows-x86_64' -or @($facts.module.files).Count -ne 3) {
  Fault 'the list of the build names no compiled module of windows-x86_64 with its three files'
  exit 1
}
[void](New-Item -ItemType Directory -Path $Scratch -Force)
$product = Get-ProductCode
$root = Join-Path $env:LOCALAPPDATA 'Programs\SOG Suite'
if (Test-Path -LiteralPath $root) { Fault 'the installation folder is already there on a new machine: nothing is done'; exit 1 }

Say 'msiexec /i, for this account, without a question'
$log = Join-Path $Scratch 'engine-install.log'
$ended = Invoke-Installer "/i `"$Package`" /qn /norestart /l*v `"$log`"" 'install'
Write-Host "msiexec /i ended with $ended"
$suite = $null
$alone = $false
$read = $false
$adapters = @()
try {
  if ($ended -ne 0) { Show-End $log; Fault 'the installer did not install for this account: the suite is NOT started' }
  else {
    $tree = Show-Tree $root 'after the installation'
    if ($tree.missing.Count -or $tree.changed.Count -or $tree.extra.Count) { Fault 'the installed files are not the files of the build: the suite is NOT started' }
    else {
      Say 'The compiled module where the installer laid it'
      foreach ($rel in @($facts.module.files)) {
        $item = Get-Item -LiteralPath (Join-Path $root $rel.Replace('/', '\'))
        Write-Host "  $(Clean $rel): $($item.Length) bytes, sha256 $((Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash.ToLower())"
      }
      Write-Host "  the module the archive names: sha256 $(Clean ([string]$facts.module.sha256))"

      Say 'The network of this machine, cut for the time of the start'
      $adapters = @(Get-NetAdapter | Where-Object { $_.Status -eq 'Up' })
      $adapters | ForEach-Object { Write-Host "  up before the cut: $(Clean $_.InterfaceDescription)" }
      $adapters | Disable-NetAdapter -Confirm:$false
      Start-Sleep -Seconds 3
      $alone = Get-Network
      if (-not $alone) { Fault 'this machine still sees a network, or it cannot be read: the suite is NOT started' }
      else {
        Say 'The compiled module, judged and loaded where the installer laid it (the network is cut)'
        # the three laid files judged as the builder judged them, and the module LOADED by the Python of this image
        $said = @(& python -I (Join-Path $here 'shipped_module.py') laid $root 'windows-x86_64')
        $loaded = $LASTEXITCODE
        foreach ($line in ($said | Select-Object -First 10)) { Write-Host "  $(Clean ([string]$line))" }
        if ($loaded -ne 0) { Fault 'the compiled module the installer laid is not the one of its version.json, or does not load in the Python of this machine' }

        Say 'The suite, started once (no browser is opened), until its line of the route engine'
        # as windows_as_pilot.ps1 starts it: "/s /c" and one pair of quotes around the whole line, the console in two files,
        # no keyboard behind it, no window
        $start = New-Object Diagnostics.ProcessStartInfo
        $start.FileName = Join-Path $system 'cmd.exe'
        $start.Arguments = '/d /s /c ""{0}" --no-browser > "{1}" 2> "{2}" < NUL"' -f (Join-Path $root 'lancer.cmd'), (Join-Path $Scratch 'engine.out.txt'), (Join-Path $Scratch 'engine.err.txt')
        $start.WorkingDirectory = $root
        $start.UseShellExecute = $false
        $start.CreateNoWindow = $true
        $suite = [Diagnostics.Process]::Start($start)
        $null = $suite.Handle
        # the launcher gives the first load of the module 60 s in a child of its own, then writes ONE line
        foreach ($second in 1..150) {
          $now = Read-Console
          if (@($now | Where-Object { $_ -match 'Moteur de route' }).Count) { $read = $true; break }
          if ($suite.HasExited) { break }
          Start-Sleep -Seconds 1
        }
        Write-Host "a line of the route engine on the console: $read (waited $second s)"
        # the network is read again with the suite running: still none
        if (-not (Get-Network)) { Fault 'a network came back while the suite was running' }
      }
    }
  }
}
finally {
  if ($null -ne $suite -and -not $suite.HasExited) {
    Write-Host 'the launcher was still running: stopped'
    & (Join-Path $system 'taskkill.exe') /PID $suite.Id /T /F | Out-Null
  }
  if ($adapters.Count) {
    $adapters | Enable-NetAdapter -Confirm:$false
    $back = $false
    foreach ($second in 1..90) {
      if (@(Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue).Count) { $back = $true; break }
      Start-Sleep -Seconds 1
    }
    Write-Host "the network of the machine is back: $back"
  }
}

if ($alone) {
  Say 'What the launcher wrote on its console'
  $lines = Read-Console
  foreach ($line in ($lines | Select-Object -First 200)) { Write-Host "  console: $(Clean $line)" }
  $faults = @($lines | Where-Object { $_ -match '(?i)error|permission denied|traceback' })
  if ($faults.Count) { Fault 'the console of the launcher of the installed suite carries a fault' }
  else { Write-Host 'no line with the words error, Permission denied or Traceback' }

  Say 'The route engine the launcher says'
  $engine = @($lines | Where-Object { $_ -match 'Moteur de route' } | Select-Object -First 1)
  if ($engine.Count) { Write-Host "  the console says: $(Clean ($engine[0] -replace '^.*?Moteur de route', 'Moteur de route'))" } else { Write-Host '  no line of the route engine on the console' }
  if ($engine.Count -and $engine[0] -match $ENGINE_LINE) {
    Write-Host 'verdict: on an x86_64 Windows, the launcher of the installed suite loaded the compiled module the installer laid, and says so (under an administrator account: see the limit at the head of this trial)'
  }
  elseif ($ENGINE_JUDGED) { Fault 'the launcher of the installed suite does not say it loaded the compiled module the installer laid' }
  else { Write-Host 'NOT PROVED: the launcher does not say it loaded the compiled module. Told, not judged (ENGINE_JUDGED is not true)' }

  Say 'What the start left in the installation folder'
  $tree = Show-Tree $root 'after the start'
  if ($tree.missing.Count -or $tree.changed.Count) { Fault 'a file of the package changed' }
  if ($tree.extra.Count) { Fault "the start wrote $($tree.extra.Count) path(s) under the installation folder" }
}

Say 'msiexec /x, and what is left'
if ($ended -eq 0) {
  $log = Join-Path $Scratch 'engine-remove.log'
  $gone = Invoke-Installer "/x $product /qn /norestart /l*v `"$log`"" 'remove'
  Write-Host "msiexec /x ended with $gone"
  if ($gone -ne 0) { Show-End $log; Fault 'the installer did not remove the suite' }
  if (Test-Path -LiteralPath $root) {
    $left = @(Get-ChildItem -LiteralPath $root -Recurse -Force | Select-Object -First 20)
    foreach ($item in $left) { Write-Host "  left: $(Clean $item.FullName.Substring($root.Length))" }
    Fault 'the removal left the installation folder'
  }
  else { Write-Host 'the installation folder is gone' }
}
else { Write-Host 'nothing was installed: nothing to remove' }
exit $script:code
