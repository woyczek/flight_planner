# The trial of the Windows installer on a machine of the farm, thrown away with the run (docs/technique/BUILD_FARM.md,
# section 13). Three steps, each one a call of this script by the job:
#   install: msiexec /i, silent; then what Windows registered, the files against the list of the build, the entries
#   start:   the suite started ONCE, the machine cut from every network first (read, never tried), then put back
#   remove:  msiexec /x, silent; nothing of the package may be left, and what the suite kept stays
# The script downloads nothing and reaches no site. It fails on a fault of the suite and never works around one.
param(
  [Parameter(Mandatory = $true)][ValidateSet('install', 'start', 'remove')][string]$Step,
  [Parameter(Mandatory = $true)][string]$Package,
  [Parameter(Mandatory = $true)][string]$Files,
  [Parameter(Mandatory = $true)][string]$Scratch
)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
# it installs for the account that runs it and switches every network adapter off: on a machine of the farm only
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') { Write-Host 'windows_trial: a machine of the build farm only, never a workstation'; exit 2 }
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$facts = Get-Content -Raw -LiteralPath $Files -Encoding UTF8 | ConvertFrom-Json
$layout = Get-Content -Raw -LiteralPath (Join-Path $here 'layout.json') -Encoding UTF8 | ConvertFrom-Json
$root = Join-Path $env:LOCALAPPDATA 'Programs\SOG Suite'
$keep = Join-Path $env:LOCALAPPDATA 'sog-suite'
$menu = [Environment]::GetFolderPath('Programs')
$script:code = 0

function Say([string]$text) { Write-Host ''; Write-Host "== $text" }

function Fault([string]$text) { Write-Host "::error::$text"; $script:code = 1 }

function Clean([string]$text) {
  # a line that comes from the machine or from the suite: printable characters only, cut, always after fixed words
  $plain = $text -replace '[^\u0020-\u007E\u00A0-\u00FF]', ''
  if ($plain.Length -gt 300) { $plain.Substring(0, 300) } else { $plain }
}

function Show-Log([string]$log) {
  # msiexec names the action that failed ("Return value 3") far above the end of its log, and the reason in a line that
  # carries an error number: those lines, with what stands before the first three marks, then the end. Bounded, cleaned
  if (-not (Test-Path -LiteralPath $log)) { Write-Host '  msiexec wrote no log'; return }
  $lines = @(Get-Content -LiteralPath $log)
  if (-not $lines.Count) { Write-Host '  the log of msiexec is empty'; return }
  $marks = @(0..($lines.Count - 1) | Where-Object { $lines[$_] -match 'Return value 3' } | Select-Object -First 3)
  if (-not $marks.Count) { Write-Host '  the log names no action that failed (no "Return value 3")' }
  foreach ($mark in $marks) {
    Write-Host "  an action that failed, line $($mark + 1) of $($lines.Count), and the 30 lines before it:"
    foreach ($line in $lines[([Math]::Max(0, $mark - 30))..$mark]) { Write-Host "  log: $(Clean $line)" }
  }
  # 1402, 2205, 2228 and 2262: a key or a table that is not there, which msiexec notes at every installation
  $numbered = @($lines | Where-Object { $_ -match '(^|[^0-9A-Za-z])Error [0-9]{4}\b|Note: 1: [12][0-9]{3} ' -and $_ -notmatch 'Note: 1: (1402|2205|2228|2262) ' })
  Write-Host "  $($numbered.Count) line(s) with an error number (40 at most are shown):"
  foreach ($line in ($numbered | Select-Object -First 40)) { Write-Host "  log: $(Clean $line)" }
  Write-Host '  the end of the log:'
  foreach ($line in ($lines | Select-Object -Last 40)) { Write-Host "  log: $(Clean $line)" }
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

function Show-Registration([string]$log) {
  # where Windows wrote the suite, as three reads: what the Windows Installer itself answers, the keys of the list of the
  # applications, and what its log says of the property that chooses between one account and the whole machine
  $flags = [Reflection.BindingFlags]
  $installer = New-Object -ComObject WindowsInstaller.Installer
  foreach ($name in 'AssignmentType', 'ProductName', 'VersionString') {
    $value = try { [string]$installer.GetType().InvokeMember('ProductInfo', $flags::GetProperty, $null, $installer, ([object[]]@(([string]$product), $name))) } catch { 'not answered' }
    Write-Host "  the Windows Installer says, $name`: $(Clean $value)$(if ($name -eq 'AssignmentType') { ' (0: this account, 1: the whole machine)' })"
  }
  foreach ($list in 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall', 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall', 'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall') {
    Write-Host "  $list has the suite: $(Test-Path -LiteralPath (Join-Path $list $product))"
  }
  if (Test-Path -LiteralPath $log) {
    $lines = @(Get-Content -LiteralPath $log | Where-Object { $_ -match 'ALLUSERS|MSIINSTALLPERUSER|per-user|per-machine|[Aa]ssignment' })
    Write-Host "  $($lines.Count) line(s) of the log of msiexec on the account or the machine (30 at most are shown):"
    foreach ($line in ($lines | Select-Object -First 30)) { Write-Host "  log: $(Clean $line)" }
  }
}

function Compare-Tree {
  # the installed files against the list of the build: path, size and sha256 of each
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

function Show-Tree([string]$when) {
  $tree = Compare-Tree
  Write-Host "$when`: $(@($facts.files.PSObject.Properties).Count) files expected; missing $($tree.missing.Count), changed $($tree.changed.Count), not of the package $($tree.extra.Count)"
  foreach ($kind in 'missing', 'changed', 'extra') {
    foreach ($rel in ($tree[$kind] | Sort-Object | Select-Object -First 50)) { Write-Host "  ${kind}: $(Clean $rel)" }
  }
  $tree
}

function Start-Suite([string[]]$arguments, [string]$name) {
  # lancer.cmd as a Start menu entry starts it, with no keyboard behind it (an empty file) and its console in two files
  $empty = Join-Path $Scratch 'empty.txt'
  Set-Content -LiteralPath $empty -Value '' -NoNewline
  Start-Process -FilePath (Join-Path $root 'lancer.cmd') -ArgumentList $arguments -WorkingDirectory $root -RedirectStandardInput $empty `
    -RedirectStandardOutput (Join-Path $Scratch "$name.out.txt") -RedirectStandardError (Join-Path $Scratch "$name.err.txt") -NoNewWindow -PassThru
}

function Show-Console([string]$name) {
  $lines = @()
  foreach ($part in 'out', 'err') {
    $path = Join-Path $Scratch "$name.$part.txt"
    if (Test-Path -LiteralPath $path) { $lines += @(Get-Content -LiteralPath $path -Encoding UTF8) }
  }
  foreach ($line in $lines) { Write-Host "  $(Clean $line)" }
  , $lines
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

$product = Get-ProductCode
$registered = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\$product"

if ($Step -eq 'install') {
  Say 'The account of the trial, and the package'
  $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
  $admin = (New-Object Security.Principal.WindowsPrincipal $identity).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
  Write-Host "administrator rights on: $admin"
  if ($admin) { Write-Host '::warning::the account of this machine is an administrator with its rights on: what a standard account would meet is NOT proved here' }
  Write-Host "signature of the package, as Windows reads it: $((Get-AuthenticodeSignature -LiteralPath $Package).Status)"
  if ((Test-Path -LiteralPath $root) -or (Test-Path -LiteralPath $keep)) { Fault 'the machine already has a folder of the suite before the installation' }

  Say 'msiexec /i, silent, for this account'
  $log = Join-Path $Scratch 'install.log'
  $done = Start-Process -FilePath (Join-Path $env:SystemRoot 'System32\msiexec.exe') -ArgumentList @('/i', "`"$Package`"", '/qn', '/norestart', '/l*v', "`"$log`"") -Wait -PassThru
  Write-Host "msiexec ended with $($done.ExitCode)"
  if ($done.ExitCode -ne 0) {
    Show-Log $log
    Fault 'the installation failed'
    exit 1
  }

  Say 'What Windows registered'
  Show-Registration $log
  if (Test-Path -LiteralPath $registered) {
    $entry = Get-ItemProperty -LiteralPath $registered
    Write-Host "for this account: $(Clean $entry.DisplayName), version $(Clean $entry.DisplayVersion)"
    if ($entry.DisplayName -ne 'SOG Suite' -or $entry.DisplayVersion -ne $facts.product_version) { Fault 'the name or the version Windows registered is not the one of the build' }
  }
  else { Fault 'Windows did not register the suite for this account' }
  foreach ($machine in 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall', 'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall') {
    if (Test-Path -LiteralPath (Join-Path $machine $product)) { Fault 'the suite is registered for the whole machine' }
  }

  Say 'The installed files, against the list of the build'
  $tree = Show-Tree 'after the installation'
  if ($tree.missing.Count -or $tree.changed.Count -or $tree.extra.Count) { Fault 'the installed files are not the files of the build' }
  $marker = [IO.File]::ReadAllText((Join-Path $root $layout.marker))
  if ($marker -ne "windows`n") { Fault 'installed.txt does not say windows' } else { Write-Host 'installed.txt says: windows' }

  Say 'The entries of the Start menu (the names of a system in English)'
  $shell = New-Object -ComObject WScript.Shell
  foreach ($entry in $layout.entries) {
    $path = Join-Path $menu ($entry.name.en + '.lnk')
    if (-not (Test-Path -LiteralPath $path)) { Fault "no entry named $($entry.name.en)"; continue }
    $link = $shell.CreateShortcut($path)
    $arguments = (@($entry.args) | ForEach-Object { "`"$_`"" }) -join ' '
    Write-Host "$($entry.name.en): $(Clean $link.TargetPath) $(Clean $link.Arguments)"
    if ($link.TargetPath -ne (Join-Path $root 'lancer.cmd') -or $link.Arguments -ne $arguments -or $link.WorkingDirectory.TrimEnd('\') -ne $root) {
      Fault "the entry $($entry.name.en) does not start lancer.cmd of the installed suite with its own page"
    }
  }

}

if ($Step -eq 'start') {
  # the job plays this step even when the step before it found a fault, as long as the files are the ones of the build
  Say 'The installed files, before the start'
  $tree = Show-Tree 'before the start'
  if ($tree.missing.Count -or $tree.changed.Count -or $tree.extra.Count) { Fault 'the installed files are not the files of the build: the suite is NOT started'; exit 1 }
  Say 'The network of this machine, cut for the time of the start'
  $adapters = @(Get-NetAdapter | Where-Object { $_.Status -eq 'Up' })
  $adapters | ForEach-Object { Write-Host "  up before the cut: $(Clean $_.InterfaceDescription)" }
  $suite = $null
  $probe = 1
  $alone = $false
  try {
    $adapters | Disable-NetAdapter -Confirm:$false
    Start-Sleep -Seconds 3
    $alone = Get-Network
    if (-not $alone) { Fault 'this machine still sees a network, or it cannot be read: the suite is NOT started' }
    else {
      Say 'The help of the launcher, through lancer.cmd'
      $help = Start-Suite @('--help') 'help'
      if (-not $help.WaitForExit(120000)) { & (Join-Path $env:SystemRoot 'System32\taskkill.exe') /PID $help.Id /T /F | Out-Null; Fault 'the help of the launcher did not end in 120 s' }
      $said = Show-Console 'help'
      if (-not ($said -match '--page')) { Fault 'the help of the launcher does not name --page' }
      $tree = Show-Tree 'after the help'
      if ($tree.missing.Count -or $tree.changed.Count -or $tree.extra.Count) { Fault 'showing the help changed the installation folder' }
      Say 'The suite, started once (no browser is opened)'
      $suite = Start-Suite @('--no-browser') 'launcher'
      & python (Join-Path $here 'trial_probe.py') windows
      $probe = $LASTEXITCODE
      # the network is read again with the suite running: still none
      if (-not (Get-Network)) { Fault 'a network came back while the suite was running' }
    }
  }
  finally {
    if ($null -ne $suite -and -not $suite.HasExited) {
      Write-Host 'the launcher was still running: stopped'
      & (Join-Path $env:SystemRoot 'System32\taskkill.exe') /PID $suite.Id /T /F | Out-Null
    }
    $adapters | Enable-NetAdapter -Confirm:$false
    $back = $false
    foreach ($second in 1..90) {
      if (@(Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue).Count) { $back = $true; break }
      Start-Sleep -Seconds 1
    }
    Write-Host "the network of the machine is back: $back"
  }
  if (-not $alone) { exit 1 }
  if ($probe -ne 0) { Fault 'the launcher did not answer as an installed suite' }

  Say 'What the launcher wrote on its console'
  $said = Show-Console 'launcher'
  $folder = @($said | Where-Object { $_ -match 'Dossier' } | Select-Object -First 1)
  if ($folder.Count) { Write-Host "  the console says: $(Clean $folder[0])" } else { Write-Host '  no line with the word Dossier on the console' }
  $faults = @($said | Where-Object { $_ -match '(?i)error|permission denied|traceback' })
  if ($faults.Count) {
    $faults | Select-Object -First 20 | ForEach-Object { Write-Host "  a fault: $(Clean $_)" }
    Fault 'the console of the launcher of the installed suite carries a fault'
  }
  else { Write-Host 'no line with the words error, Permission denied or Traceback' }

  Say 'The folder of what the suite keeps'
  if (Test-Path -LiteralPath $keep) {
    Get-ChildItem -LiteralPath $keep -Recurse -Force | Select-Object -First 200 | ForEach-Object { Write-Host "  $(Clean $_.FullName.Substring($env:LOCALAPPDATA.Length + 1))" }
  }
  else { Fault 'the launcher of the installed suite made no folder of state in the account' }

  Say 'What the start left in the installation folder'
  $tree = Show-Tree 'after the start'
  if ($tree.missing.Count -or $tree.changed.Count) { Fault 'a file of the package changed' }
  if ($tree.extra.Count) { Fault "the start wrote $($tree.extra.Count) path(s) under the installation folder" }
  Write-Host 'what the start wrote elsewhere in this account is NOT judged here: the account is the one of the machine, whose own folders change by themselves'
}

if ($Step -eq 'remove') {
  Say 'msiexec /x, silent'
  $kept = @(Get-ChildItem -LiteralPath $keep -Recurse -Force -ErrorAction SilentlyContinue).Count
  $log = Join-Path $Scratch 'remove.log'
  $done = Start-Process -FilePath (Join-Path $env:SystemRoot 'System32\msiexec.exe') -ArgumentList @('/x', $product, '/qn', '/norestart', '/l*v', "`"$log`"") -Wait -PassThru
  Write-Host "msiexec ended with $($done.ExitCode)"
  if ($done.ExitCode -eq 1605) {
    # Windows does not know the package: the installation of this run did not end, there is nothing to remove
    Fault 'Windows does not know the package (msiexec 1605): the installation did not end, nothing is removed'
  }
  elseif ($done.ExitCode -ne 0) {
    Show-Log $log
    Fault 'the removal failed'
  }

  Say 'What is left'
  if (Test-Path -LiteralPath $root) {
    $left = @(Get-ChildItem -LiteralPath $root -Recurse -Force)
    $left | Select-Object -First 50 | ForEach-Object { Write-Host "  left: $(Clean $_.FullName.Substring($root.Length))" }
    Fault "the removal left the installation folder, with $($left.Count) path(s) in it"
  }
  else { Write-Host 'the installation folder is gone' }
  foreach ($entry in $layout.entries) {
    if (Test-Path -LiteralPath (Join-Path $menu ($entry.name.en + '.lnk'))) { Fault "the entry $($entry.name.en) is still in the Start menu" }
  }
  if (Test-Path -LiteralPath $registered) { Fault 'Windows still lists the suite for this account' } else { Write-Host 'Windows no longer lists the suite; no entry of the Start menu is left' }
  $after = @(Get-ChildItem -LiteralPath $keep -Recurse -Force -ErrorAction SilentlyContinue).Count
  Write-Host "$after path(s) of the state of the account stay in its own folder ($kept before the removal)"
  if ($after -ne $kept) { Fault 'the removal changed what the suite kept' }
}

exit $script:code
