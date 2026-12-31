# The trial of the Windows installer on a machine of the farm, thrown away with the run (docs/technique/BUILD_FARM.md,
# section 13). The installer is for ONE account and asks no administrator right, so the trial plays it as a pilot
# would: under a STANDARD account it makes for itself ("sogpilot", member of Users only), never under the account of
# the machine, which is an administrator. Three steps, each one a call of this script by the job, and a fourth one in
# the job of the upgrade:
#   install: the account made (its name read absent first); msiexec /i, silent, AS THE PILOT; then what Windows
#            registered, the files against the list of the build, the entries
#   start:   the suite started ONCE as the pilot, the machine cut from every network first (read, never tried)
#   remove:  first what ANOTHER account of the station gets of the suite: a second standard account ("sogneighbour"),
#            made and taken away within this step, asks the Windows Installer, reads the line of the list of the
#            applications, and asks for a removal that Windows must refuse. Then msiexec /x, silent, as the pilot;
#            nothing of the package may be left, what the suite kept stays; then the programs of the account are
#            stopped by its number and the account is taken away
#   upgrade: (the job of the upgrade only, between two starts) -Package is the SAME suite under the number that
#            follows, built for this trial only, -Older the package of this commit, which the pilot installed and
#            started. A file of the pilot is written in what the suite keeps; the following version is installed over
#            the older one, as the pilot; then ONE line of the list of the applications, the following version, the
#            files against its list, the file of the pilot and the state untouched, the entries. Then the older
#            installer over the following version: Windows must refuse it with the sentence of the package, in the
#            language it chose for the account and in each other language asked by its number, and nothing may
#            have changed
# This script runs as the account of the machine: it makes the account, cuts the network, and READS what the pilot
# got. Every program of the suite and of Windows Installer is started as the pilot (windows_as_pilot.ps1).
# The password of the account is 32 random bytes, set again at each step, kept in this process only: never printed,
# never written. The script downloads nothing and reaches no site. It fails on a fault of the suite and never works
# around one.
param(
  [Parameter(Mandatory = $true)][ValidateSet('install', 'start', 'upgrade', 'remove')][string]$Step,
  [Parameter(Mandatory = $true)][string]$Package,
  [Parameter(Mandatory = $true)][string]$Files,
  [Parameter(Mandatory = $true)][string]$Scratch,
  # the step of the upgrade only: the package the account holds before it, and the list of its build
  [string]$Older = '',
  [string]$OlderFiles = ''
)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
# it makes an account, installs for it and switches every network adapter off: on a machine of the farm only
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') { Write-Host 'windows_trial: a machine of the build farm only, never a workstation'; exit 2 }
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$facts = Get-Content -Raw -LiteralPath $Files -Encoding UTF8 | ConvertFrom-Json
$layout = Get-Content -Raw -LiteralPath (Join-Path $here 'layout.json') -Encoding UTF8 | ConvertFrom-Json
$PILOT = 'sogpilot'
$NEIGHBOUR = 'sogneighbour'
# what the file of the pilot says, in the step of the upgrade
$WITNESS = 'a file of the pilot, written before the upgrade'
$system = Join-Path $env:SystemRoot 'System32'
# written by the installation step once it made the account, with the number of the account: the two other steps
# touch that account and no other. Beside the folder of the trial, not in it; a mark someone changed is refused all
# the same, since the name AND the number of the account must be the ones of the machine
$made = Join-Path (Split-Path -Parent $Scratch) 'sog-trial-pilot.made'
$script:code = 0
$script:login = $null
$script:sid = ''
# the second account, of the last step only: who it logs in as, and its number
$script:nearLogin = $null
$script:nearSid = ''
$script:local = ''
$script:root = ''
$script:keep = ''
$script:menu = ''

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

function Get-ProductCode([string]$path = $Package) {
  # the identifier Windows knows a package by, read in the package itself
  $flags = [Reflection.BindingFlags]
  $installer = New-Object -ComObject WindowsInstaller.Installer
  $database = $installer.GetType().InvokeMember('OpenDatabase', $flags::InvokeMethod, $null, $installer, ([object[]]@(([string]$path), 0)))
  $view = $database.GetType().InvokeMember('OpenView', $flags::InvokeMethod, $null, $database, ([object[]]@("SELECT ``Value`` FROM ``Property`` WHERE ``Property`` = 'ProductCode'")))
  [void]$view.GetType().InvokeMember('Execute', $flags::InvokeMethod, $null, $view, $null)
  $record = $view.GetType().InvokeMember('Fetch', $flags::InvokeMethod, $null, $view, $null)
  $value = [string]$record.GetType().InvokeMember('StringData', $flags::GetProperty, $null, $record, ([object[]]@(1)))
  [void]$view.GetType().InvokeMember('Close', $flags::InvokeMethod, $null, $view, $null)
  if ($value -notmatch '^\{[0-9A-F]{8}(-[0-9A-F]{4}){3}-[0-9A-F]{12}\}$') { throw 'the package does not say its product code' }
  $value
}

function New-Secret {
  # a password nobody reads: 32 random bytes and the four kinds of characters Windows may ask for
  $bytes = New-Object byte[] 32
  $random = [Security.Cryptography.RandomNumberGenerator]::Create()
  $random.GetBytes($bytes)
  $random.Dispose()
  $secret = New-Object Security.SecureString
  foreach ($one in ([Convert]::ToBase64String($bytes) + 'aA1!').ToCharArray()) { $secret.AppendChar($one) }
  $secret.MakeReadOnly()
  , $secret
}

function Set-Pilot([string]$sid, $secret) {
  $script:sid = $sid
  $script:login = New-Object Management.Automation.PSCredential ("$env:COMPUTERNAME\$PILOT", $secret)
  # the folder of the trial: the pilot reads the package there, and his programs write their logs there
  & (Join-Path $system 'icacls.exe') $Scratch /grant "*${sid}:(OI)(CI)M" /T /Q | Out-Null
  if ($LASTEXITCODE -ne 0) { throw 'the folder of the trial could not be opened to the pilot' }
  Copy-Item -LiteralPath (Join-Path $here 'windows_as_pilot.ps1') -Destination (Join-Path $Scratch 'windows_as_pilot.ps1') -Force
}

function New-Pilot {
  # the name and the folder must be new on this machine: the trial makes its account, it never takes one that exists
  # (its programs are stopped by number at the end, and the account is taken away)
  $profiles = Split-Path -Parent $env:USERPROFILE
  if (@(Get-LocalUser | Where-Object { $_.Name -eq $PILOT }).Count -or (Test-Path -LiteralPath (Join-Path $profiles $PILOT)) -or (Test-Path -LiteralPath $made)) {
    Fault "an account $PILOT, its folder or the mark of a trial exists on this machine before the trial: nothing is made, nothing is installed"
    exit 1
  }
  $secret = New-Secret
  $account = New-LocalUser -Name $PILOT -Password $secret -Description 'Trial account of the SOG suite installer'
  $sid = $account.SID.Value
  if ($sid -notmatch '^S-1-5-21-[0-9-]+$') {
    # the name was read absent a moment ago, so it is the account just made: taken away by its name, in this one case
    # (a removal that fails is said, and the fault that follows stays the one of the number)
    try { Remove-LocalUser -Name $PILOT } catch { Write-Host "  the account just made could not be taken away by its name: $(Clean $_.Exception.Message)" }
    throw 'the account made has not the number of a local account'
  }
  [IO.File]::WriteAllText($made, $sid)
  # "Users" (S-1-5-32-545) and no other group: a standard account
  Add-LocalGroupMember -SID 'S-1-5-32-545' -Member $sid
  Set-Pilot $sid $secret
}

function Use-Pilot {
  # the account the installation step made, and no other: same name, same number. A new password at each step
  if (-not (Test-Path -LiteralPath $made)) { return $false }
  $sid = [IO.File]::ReadAllText($made).Trim()
  if ($sid -notmatch '^S-1-5-21-[0-9-]+$' -or -not @(Get-LocalUser | Where-Object { $_.Name -eq $PILOT -and $_.SID.Value -eq $sid }).Count) { return $false }
  $secret = New-Secret
  Set-LocalUser -SID $sid -Password $secret
  Set-Pilot $sid $secret
  $true
}

function Get-Console([string]$name, [string]$part) {
  # one of the two files a program of an account writes itself: the ones of the second account (names in "near-") are
  # in the one folder it may write in. Whatever is read back from that folder is the text of another account: it is
  # shown through Clean and after fixed words, like every line of a program of the pilot, and never used otherwise
  $folder = if ($name -like 'near-*') { Join-Path $Scratch 'near' } else { $Scratch }
  Join-Path $folder "$name.$part.txt"
}

function Start-Pilot([string]$file, [string]$arguments, [string]$name, [string]$folder = $Scratch, $login = $script:login) {
  # one program as the pilot (or as the second account, when its login is given), with his own profile, no keyboard
  # behind it and its console in two files of the folder of the trial. The order (program, arguments, folder, the two
  # files) goes in a file, read by windows_as_pilot.ps1
  foreach ($part in 'out', 'err') { Remove-Item -LiteralPath (Get-Console $name $part) -Force -ErrorAction SilentlyContinue }
  foreach ($part in 'pilot.out', 'pilot.err') { Remove-Item -LiteralPath (Join-Path $Scratch "$name.$part.txt") -Force -ErrorAction SilentlyContinue }
  $order = Join-Path $Scratch "$name.order.json"
  $asked = @{ file = $file; arguments = $arguments; folder = $folder; out = (Get-Console $name 'out'); err = (Get-Console $name 'err') }
  [IO.File]::WriteAllText($order, ($asked | ConvertTo-Json), (New-Object Text.UTF8Encoding($false)))
  $empty = Join-Path $Scratch 'empty.txt'
  [IO.File]::WriteAllText($empty, '')
  # "-ExecutionPolicy Bypass": a Windows that runs no script file at all would refuse this file of the repository.
  # The word holds for this one process and changes no setting of the machine
  $line = "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File `"$(Join-Path $Scratch 'windows_as_pilot.ps1')`" `"$order`""
  $program = Start-Process -FilePath (Join-Path $system 'WindowsPowerShell\v1.0\powershell.exe') -ArgumentList $line -Credential $login -LoadUserProfile `
    -WorkingDirectory $Scratch -RedirectStandardInput $empty -RedirectStandardOutput (Join-Path $Scratch "$name.pilot.out.txt") `
    -RedirectStandardError (Join-Path $Scratch "$name.pilot.err.txt") -PassThru
  $null = $program.Handle                   # kept from now on: the exit code is read through it
  , $program
}

function Stop-Tree($program) {
  # the program and every program it started; what taskkill says of a program already gone stays on the console
  & (Join-Path $system 'taskkill.exe') /PID $program.Id /T /F | Out-Null
}

function Invoke-Pilot([string]$file, [string]$arguments, [string]$name, [int]$seconds = 120, [string]$folder = $Scratch, $login = $script:login) {
  # the same, waited for: its exit code, or $null when it did not end in time (it is then stopped, and that is a fault)
  $program = Start-Pilot $file $arguments $name $folder $login
  if (-not $program.WaitForExit($seconds * 1000)) {
    Stop-Tree $program
    Fault "a program of an account of the trial ($name) did not end in $seconds s"
    return $null
  }
  $program.WaitForExit()
  $program.ExitCode
}

function Read-Pilot([string]$name) {
  # what the program wrote, then what windows_as_pilot.ps1 itself said (a refusal, an error of PowerShell)
  $lines = @()
  foreach ($path in (Get-Console $name 'out'), (Get-Console $name 'err'), (Join-Path $Scratch "$name.pilot.out.txt"), (Join-Path $Scratch "$name.pilot.err.txt")) {
    if (Test-Path -LiteralPath $path) { $lines += @(Get-Content -LiteralPath $path -Encoding UTF8) }
  }
  , $lines
}

function Show-Console([string]$name) {
  # what a program of the pilot wrote: always after fixed words, so that no line of it can start as an order to the job
  $lines = Read-Pilot $name
  foreach ($line in $lines) { Write-Host "  console: $(Clean $line)" }
  , $lines
}

function Test-Standard([string]$number, $login, [string]$whose, [string]$name) {
  # who the programs of an account of the trial run as: asked as that account, never supposed. The account this trial
  # made (its number), without the group of the administrators, with the rights of a standard program
  $code = Invoke-Pilot (Join-Path $system 'whoami.exe') '/user /groups /fo csv /nh' $name 300 $Scratch $login
  $who = Read-Pilot $name
  $him = @($who | Where-Object { $_.Contains($number) }).Count -gt 0
  $admin = @($who | Where-Object { $_.Contains('S-1-5-32-544') }).Count -gt 0
  $medium = @($who | Where-Object { $_.Contains('S-1-16-8192') }).Count -gt 0
  Write-Host "the programs of $whose run as the account this trial made: $him; the group of the administrators in their rights: $admin; rights of a standard program (medium level): $medium"
  if ($code -ne 0 -or -not $him -or $admin -or -not $medium) {
    $who | Select-Object -First 20 | ForEach-Object { Write-Host "  whoami: $(Clean $_)" }
    return $false
  }
  $true
}

function Read-PilotFolders {
  # who the programs of the pilot run as, and where Windows puts his folders: asked as him, never supposed
  if (-not (Test-Standard $script:sid $script:login 'the pilot' 'who')) {
    Fault 'the programs of the trial do not run as a standard account of their own: nothing is done'
    return $false
  }
  $code = Invoke-Pilot (Join-Path $system 'cmd.exe') '/d /c set' 'set'
  $said = @{}
  foreach ($line in (Read-Pilot 'set')) { if ($line -match '^([^=]+)=(.*)$') { $said[$matches[1]] = $matches[2] } }
  $folder = [string]$said['USERPROFILE']
  $local = [string]$said['LOCALAPPDATA']
  $roaming = [string]$said['APPDATA']
  if ($code -ne 0 -or [string]$said['USERNAME'] -ne $PILOT -or -not $folder -or (Split-Path -Leaf $folder) -ne $PILOT -or -not (Test-Path -LiteralPath $folder) `
      -or -not $local.StartsWith($folder + '\') -or -not $roaming.StartsWith($folder + '\') -or $folder -eq $env:USERPROFILE) {
    Fault 'the programs of the pilot do not get folders of his own: nothing is done'
    return $false
  }
  Write-Host "the folder of the pilot: $(Clean $folder)"
  $script:local = $local
  $script:root = Join-Path $local 'Programs\SOG Suite'
  $script:keep = Join-Path $local 'sog-suite'
  $script:menu = Join-Path $roaming 'Microsoft\Windows\Start Menu\Programs'
  $true
}

function Stop-Programs([string]$number, [string]$whose) {
  # by the number of the account, never by a name: every program still running under it
  if ($number -notmatch '^S-1-5-21-[0-9-]+$' -or $number -eq [Security.Principal.WindowsIdentity]::GetCurrent().User.Value) { return }
  foreach ($one in @(Get-CimInstance -ClassName Win32_Process)) {
    $owner = try { (Invoke-CimMethod -InputObject $one -MethodName GetOwnerSid).Sid } catch { $null }
    if ($owner -eq $number) {
      Write-Host "  a program of $whose was still running: $(Clean $one.Name), stopped"
      Stop-Process -Id $one.ProcessId -Force -ErrorAction SilentlyContinue
    }
  }
}

function Get-Listed([string]$of = $product) {
  # the line of the list of the applications of the pilot, read by him in his own part of the registry
  $code = Invoke-Pilot (Join-Path $system 'reg.exe') "query HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\$of" 'listed'
  $entry = @{ there = ($code -eq 0); name = ''; version = '' }
  foreach ($line in (Read-Pilot 'listed')) {
    if ($line -match '^\s+DisplayName\s+REG_SZ\s+(.*)$') { $entry.name = $matches[1].Trim() }
    if ($line -match '^\s+DisplayVersion\s+REG_SZ\s+(.*)$') { $entry.version = $matches[1].Trim() }
  }
  $entry
}

function Get-Links {
  # the entries of the Start menu of the pilot, read BY HIM: a shortcut keeps its target as "a file of the folder of
  # local applications of the account", and Windows gives another account that reads it the path in ITS OWN folder
  # (run 52505828721). One line an entry: the word "link", then name, target, arguments and folder, between tabs
  $text = "`$s = New-Object -ComObject WScript.Shell; Get-ChildItem -LiteralPath ([Environment]::GetFolderPath('Programs')) -Filter '*.lnk' -File | " +
    "ForEach-Object { `$l = `$s.CreateShortcut(`$_.FullName); 'link' + [char]9 + `$_.BaseName + [char]9 + `$l.TargetPath + [char]9 + `$l.Arguments + [char]9 + `$l.WorkingDirectory }"
  $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($text))
  $code = Invoke-Pilot (Join-Path $system 'WindowsPowerShell\v1.0\powershell.exe') "-NoProfile -NonInteractive -EncodedCommand $encoded" 'links'
  $links = @{}
  if ($code -ne 0) { return $links }
  foreach ($line in (Read-Pilot 'links')) {
    $parts = $line.Split([char]9)
    if ($parts.Count -eq 5 -and $parts[0] -eq 'link') { $links[$parts[1]] = @{ target = $parts[2]; arguments = $parts[3]; folder = $parts[4] } }
  }
  $links
}

function Get-Packed([string]$code) {
  # the name Windows Installer gives a product in its own keys: the digits of its code, turned group by group
  $hex = $code -replace '[{}-]', ''
  $out = ''
  foreach ($group in @(0, 8), @(8, 4), @(12, 4)) {
    $part = $hex.Substring($group[0], $group[1]).ToCharArray()
    [array]::Reverse($part)
    $out += -join $part
  }
  foreach ($at in 16, 18, 20, 22, 24, 26, 28, 30) { $out += $hex.Substring($at + 1, 1) + $hex.Substring($at, 1) }
  $out
}

function Get-State($login, [string]$name = 'state', [string]$of = $product) {
  # what the Windows Installer answers of the suite to one account: 5 installed for it, 2 installed for another
  # account, -1 not known to it. Asked as the account whose login is given; without one, as the account of the machine
  if ($null -ne $login) {
    $code = Invoke-Pilot (Join-Path $system 'WindowsPowerShell\v1.0\powershell.exe') "-NoProfile -NonInteractive -Command `"(New-Object -ComObject WindowsInstaller.Installer).ProductState('$of')`"" $name 120 $Scratch $login
    $said = Read-Pilot $name
    $lines = @($said | Where-Object { $_ -match '^-?[0-9]+$' })
    if ($code -eq 0 -and $lines.Count -eq 1) { return [int]$lines[0] }
    return $null
  }
  $installer = New-Object -ComObject WindowsInstaller.Installer
  try { [int]$installer.GetType().InvokeMember('ProductState', [Reflection.BindingFlags]::GetProperty, $null, $installer, ([object[]]@(([string]$of)))) } catch { $null }
}

function Show-Registration([string]$log) {
  # where Windows wrote the suite: the keys of the list of the applications on the side of the machine, where the
  # Windows Installer keeps the product, and what its log says of the property that chooses between one account and
  # the whole machine. Printed, and given back to the verdict: the lines found ("rows"), whether the product is kept
  # for the machine ("forMachine"), and the numbers the log gives after "Assignment=" (0: one account)
  $found = @{ rows = @(); forMachine = $false; assigned = @() }
  foreach ($list in 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall', 'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall') {
    $key = Join-Path $list $product
    Write-Host "  $list has the suite: $(Test-Path -LiteralPath $key)"
    if (Test-Path -LiteralPath $key) {
      # what that line of the list holds: "WindowsInstaller 1" is an entry Windows shows through the Installer
      $values = Get-ItemProperty -LiteralPath $key
      $row = @{ list = $list }
      foreach ($name in 'DisplayName', 'DisplayVersion', 'Publisher', 'WindowsInstaller', 'SystemComponent', 'UninstallString', 'InstallLocation', 'InstallSource') {
        $value = $values.PSObject.Properties[$name]
        if ($null -ne $value) {
          $row[$name] = [string]$value.Value
          Write-Host "  key: $name = $(Clean ([string]$value.Value))"
        }
      }
      $found['rows'] += $row
    }
  }
  # the keys Windows Installer keeps of a product: under the number of the account for an installation of one
  # account, under S-1-5-18 for one of the whole machine
  $kept = 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Installer\UserData'
  $packed = Get-Packed $product
  $found['forMachine'] = Test-Path -LiteralPath (Join-Path $kept "S-1-5-18\Products\$packed")
  Write-Host "  the Windows Installer keeps the product under the number of the pilot: $(Test-Path -LiteralPath (Join-Path $kept "$script:sid\Products\$packed")); under the machine (S-1-5-18): $($found['forMachine'])"
  if (Test-Path -LiteralPath $log) {
    $lines = @(Get-Content -LiteralPath $log | Where-Object { $_ -match 'ALLUSERS|MSIINSTALLPERUSER|per-user|per-machine|Assignment=' })
    Write-Host "  $($lines.Count) line(s) of the log of msiexec on the account or the machine (30 at most are shown):"
    foreach ($line in ($lines | Select-Object -First 30)) { Write-Host "  log: $(Clean $line)" }
    foreach ($line in $lines) { if ($line -match 'Assignment=([0-9]{1,4})') { $found['assigned'] += [int]$matches[1] } }
  }
  $found
}

function New-Neighbour {
  # a second standard account, for the time of the last step only. Same rules as for the pilot: its name and its
  # folder are read absent first, it is a member of Users only, nobody reads its password
  $profiles = Split-Path -Parent $env:USERPROFILE
  if (@(Get-LocalUser | Where-Object { $_.Name -eq $NEIGHBOUR }).Count -or (Test-Path -LiteralPath (Join-Path $profiles $NEIGHBOUR))) {
    Fault "an account $NEIGHBOUR or its folder exists on this machine before the trial: the second account is not made"
    return $false
  }
  $secret = New-Secret
  $account = New-LocalUser -Name $NEIGHBOUR -Password $secret -Description 'Second trial account of the SOG suite installer'
  $number = $account.SID.Value
  if ($number -notmatch '^S-1-5-21-[0-9-]+$') {
    # the name was read absent a moment ago, so it is the account just made: taken away by its name, in this one case
    # (a removal that fails is said, and the fault that follows stays the one of the number)
    try { Remove-LocalUser -Name $NEIGHBOUR } catch { Write-Host "  the account just made could not be taken away by its name: $(Clean $_.Exception.Message)" }
    throw 'the second account made has not the number of a local account'
  }
  # known from here on: the end of the step takes this account away, whatever happens next
  $script:nearSid = $number
  Add-LocalGroupMember -SID 'S-1-5-32-545' -Member $number
  $script:nearLogin = New-Object Management.Automation.PSCredential ("$env:COMPUTERNAME\$NEIGHBOUR", $secret)
  # the folder of the trial: its programs READ their order and windows_as_pilot.ps1 there, and change nothing of what
  # the pilot starts afterwards; they write their console and the log of msiexec in one folder of their own
  & (Join-Path $system 'icacls.exe') $Scratch /grant "*${number}:(OI)(CI)RX" /T /Q | Out-Null
  if ($LASTEXITCODE -ne 0) { throw 'the folder of the trial could not be opened to the second account' }
  $near = Join-Path $Scratch 'near'
  [void](New-Item -ItemType Directory -Path $near -Force)
  & (Join-Path $system 'icacls.exe') $near /grant "*${number}:(OI)(CI)M" /Q | Out-Null
  if ($LASTEXITCODE -ne 0) { throw 'the folder of the second account could not be opened to it' }
  $true
}

function Remove-Neighbour {
  # the second account, by its number: its programs stopped, then the account taken away
  if ($script:nearSid -notmatch '^S-1-5-21-[0-9-]+$') { return }
  Stop-Programs $script:nearSid 'the second account'
  Remove-LocalUser -SID $script:nearSid
  if (@(Get-LocalUser | Where-Object { $_.Name -eq $NEIGHBOUR }).Count) { Fault "the account $NEIGHBOUR is still on the machine" } else { Write-Host "the account $NEIGHBOUR is no longer on the machine" }
}

function Test-Neighbour {
  # what another standard account of the station (the computer of a family) gets of the suite the pilot installed:
  # the answer of the Windows Installer, what it reads of the line on the side of the machine (printed, NOT judged),
  # and a removal it asks for, which Windows must refuse without touching a file
  if (-not (New-Neighbour)) { return }
  if (-not (Test-Standard $script:nearSid $script:nearLogin 'the second account' 'near-who')) {
    Fault 'the programs of the second account do not run as a standard account of their own: nothing is asked as it'
    return
  }
  $state = Get-State $script:nearLogin 'near-state'
  Write-Host "the Windows Installer says of the suite, to the second account: $state (2: installed for another account)"
  if ($state -ne 2) { Fault 'the Windows Installer does not answer the second account that the suite is installed for another account' }
  foreach ($list in 'HKLM\Software\Microsoft\Windows\CurrentVersion\Uninstall', 'HKLM\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall') {
    $code = Invoke-Pilot (Join-Path $system 'reg.exe') "query $list\$product" 'near-key' 120 $Scratch $script:nearLogin
    Write-Host "  what the second account reads of $list (reg.exe ended with $code; printed, not judged; 60 lines at most):"
    $said = Read-Pilot 'near-key'
    foreach ($line in ($said | Select-Object -First 60)) { Write-Host "  reads: $(Clean $line)" }
  }
  $log = Join-Path $Scratch 'near\remove.log'
  $ended = Invoke-Pilot (Join-Path $system 'msiexec.exe') "/x $product /qn /norestart /l*v `"$log`"" 'near-remove' 900 $Scratch $script:nearLogin
  Write-Host "msiexec /x, asked by the second account, ended with $ended (1605: Windows knows no such product for this account)"
  if ($ended -ne 1605) {
    Show-Log $log
    Fault 'the removal asked by another account was not refused with 1605'
  }
  $tree = Show-Tree 'after the removal asked by the second account'
  if ($tree.missing.Count -or $tree.changed.Count -or $tree.extra.Count) { Fault 'the removal asked by another account changed the installed files' }
  $his = Get-State $script:login
  Write-Host "the Windows Installer says of the suite, to the pilot, after it: $his (5: installed for the account that asks)"
  if ($his -ne 5) { Fault 'after the removal asked by another account, the suite is no longer installed for the pilot' }
}

function Test-Entries {
  # the entries of the Start menu of the pilot, against layout.json: each one starts lancer.cmd of the installed suite
  $links = Get-Links
  foreach ($entry in $layout.entries) {
    $path = Join-Path $script:menu ($entry.name.en + '.lnk')
    $link = $links[$entry.name.en]
    if (-not (Test-Path -LiteralPath $path) -or $null -eq $link) { Fault "no entry named $($entry.name.en)"; continue }
    $arguments = (@($entry.args) | ForEach-Object { "`"$_`"" }) -join ' '
    Write-Host "$($entry.name.en): $(Clean $link.target) $(Clean $link.arguments)"
    if ($link.target -ne (Join-Path $script:root 'lancer.cmd') -or $link.arguments -ne $arguments -or $link.folder.TrimEnd('\') -ne $script:root) {
      Fault "the entry $($entry.name.en) does not start lancer.cmd of the installed suite with its own page"
    }
  }
}

function Get-Lines {
  # every line named as the suite in the two lists of the applications on the side of the machine: the product and
  # the version each one gives
  $rows = @()
  foreach ($list in 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall', 'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall') {
    if (-not (Test-Path -LiteralPath $list)) { continue }
    foreach ($key in @(Get-ChildItem -LiteralPath $list)) {
      if ([string]$key.GetValue('DisplayName') -eq 'SOG Suite') { $rows += @{ product = [string]$key.PSChildName; version = [string]$key.GetValue('DisplayVersion') } }
    }
  }
  , $rows
}

function Test-KeepLink {
  # the folder of what the suite keeps is itself a link (a junction, a symbolic link): read on the folder, not through it
  $item = Get-Item -LiteralPath $script:keep -Force -ErrorAction SilentlyContinue
  [bool]($item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint))
}

function Get-Kept {
  # what the suite keeps in the account of the pilot, path by path: a folder, or the size, the time of the last
  # writing and the sha256 of a file (a file that cannot be read is known by its size and its time). Walked folder by
  # folder: a link (a junction, a symbolic link) is noted as a link, never entered and never read, so that nothing
  # the suite could leave there makes this script read elsewhere or turn in a circle
  $paths = @{}
  $queue = New-Object Collections.Queue
  # the folder itself is a link: noted as one under the name '.', never entered
  if (Test-KeepLink) { $paths['.'] = 'link' }
  elseif (Test-Path -LiteralPath $script:keep) { $queue.Enqueue($script:keep) }
  while ($queue.Count) {
    foreach ($item in @(Get-ChildItem -LiteralPath $queue.Dequeue() -Force)) {
      $rel = $item.FullName.Substring($script:keep.Length + 1)
      if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { $paths[$rel] = 'link' }
      elseif ($item.PSIsContainer) {
        $paths[$rel] = 'folder'
        $queue.Enqueue($item.FullName)
      }
      else {
        $hash = try { (Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash } catch { 'not read' }
        $paths[$rel] = "$($item.Length) $($item.LastWriteTimeUtc.Ticks) $hash"
      }
    }
  }
  $paths
}

function Set-Witness {
  # one file in the folder of what the suite keeps, written BY THE PILOT: a fixed text, in a path Windows gave him
  $path = Join-Path $script:keep 'upgrade-witness.txt'
  $text = "[IO.File]::WriteAllText('$($path.Replace("'", "''"))', '$WITNESS')"
  $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($text))
  $code = Invoke-Pilot (Join-Path $system 'WindowsPowerShell\v1.0\powershell.exe') "-NoProfile -NonInteractive -EncodedCommand $encoded" 'witness'
  ($code -eq 0)
}

function Test-Witness {
  $path = Join-Path $script:keep 'upgrade-witness.txt'
  ((Test-Path -LiteralPath $path) -and [IO.File]::ReadAllText($path) -ceq $WITNESS)
}

function Show-Related([string]$log) {
  # what the log of msiexec says of another version of the suite it found, and of what it did about it
  if (-not (Test-Path -LiteralPath $log)) { Write-Host '  msiexec wrote no log'; return }
  $lines = @(Get-Content -LiteralPath $log | Where-Object { $_ -match 'OLDERFOUND|NEWERFOUND|FindRelatedProducts|RemoveExistingProducts|LaunchConditions' })
  Write-Host "  $($lines.Count) line(s) of the log of msiexec on another version of the suite (30 at most are shown):"
  foreach ($line in ($lines | Select-Object -First 30)) { Write-Host "  log: $(Clean $line)" }
}

function Test-Upgraded([string]$when, [string]$gone, $kept) {
  # what must hold once the following version is installed over the older one ($gone), and still hold after the
  # older installer was refused: ONE line of the list of the applications, of the following version; the Windows
  # Installer knows that version for the pilot and no longer the older one; the files of its list; the entries; the
  # file of the pilot and every path of the state, as they were before the upgrade ($kept)
  $all = @()
  $rows = Get-Lines
  foreach ($row in $rows) { $all += $row }
  foreach ($one in $gone, $product) {
    $listed = Get-Listed $one
    if ($listed.there) { $all += @{ product = $one; version = $listed.version } }
  }
  foreach ($row in $all) { Write-Host "  a line of the list of the applications named as the suite: product $(Clean $row['product']), version $(Clean $row['version'])" }
  Write-Host "${when}: $($all.Count) line(s) of the suite in the list of the applications ($($rows.Count) on the side of the machine); the version of the build of the following package: $(Clean ([string]$facts.product_version))"
  if ($all.Count -ne 1) { Fault "${when}: the list of the applications has not ONE line of the suite" }
  elseif ($all[0]['product'] -ne $product -or $all[0]['version'] -ne $facts.product_version) { Fault "${when}: the line of the suite is not the one of the following version" }
  $his = Get-State $script:login
  $old = Get-State $script:login 'state-older' $gone
  $base = 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Installer\UserData'
  $holds = Test-Path -LiteralPath (Join-Path $base "$script:sid\Products\$(Get-Packed $product)")
  $held = Test-Path -LiteralPath (Join-Path $base "$script:sid\Products\$(Get-Packed $gone)")
  Write-Host "${when}: the Windows Installer says to the pilot, of the following version: $his (5: installed for him), of the older one: $old (-1: not known); it keeps the following version under his number: $holds, the older one: $held"
  if ($his -ne 5 -or -not $holds) { Fault "${when}: the Windows Installer does not hold the following version as installed for the pilot" }
  if ($old -ne -1 -or $held) { Fault "${when}: the Windows Installer still knows the older version for the pilot" }
  $tree = Show-Tree $when
  if ($tree.missing.Count -or $tree.changed.Count -or $tree.extra.Count) { Fault "${when}: the installed files are not the files of the following version" }
  Test-Entries
  $whole = Test-Witness
  $now = Get-Kept
  $moved = @(@($kept.PSBase.Keys) + @($now.PSBase.Keys) | Sort-Object -Unique | Where-Object { $kept[$_] -cne $now[$_] })
  Write-Host "${when}: the file of the pilot says what he wrote: $whole; $($now.PSBase.Count) path(s) of the state of the account ($($kept.PSBase.Count) before the upgrade), not the same as before: $($moved.Count)"
  foreach ($rel in ($moved | Select-Object -First 20)) { Write-Host "  not the same: $(Clean $rel)" }
  if (-not $whole) { Fault "${when}: the file of the pilot is gone or changed" }
  if ($moved.Count) { Fault "${when}: what the suite kept in the account changed" }
}

function Test-Refused([string]$copy, [string]$name, [string]$more) {
  # the older installer, started by the pilot over the following version: how msiexec ended, and the languages whose
  # sentence of the package ("a more recent version is already installed") stands in its log
  $log = Join-Path $Scratch "$name.log"
  Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue
  $ended = Invoke-Pilot (Join-Path $system 'msiexec.exe') "/i `"$copy`" /qn /norestart $more/l*v `"$log`"" $name 900
  $spoken = @()
  if (Test-Path -LiteralPath $log) {
    $lines = @(Get-Content -LiteralPath $log | ForEach-Object { $_.Replace([string][char]0xA0, ' ') })
    foreach ($lang in @($sentences.Keys)) { if (@($lines | Where-Object { $_.Contains($sentences[$lang]) }).Count) { $spoken += $lang } }
  }
  @{ ended = $ended; spoken = $spoken; log = $log }
}

function Compare-Tree {
  # the installed files against the list of the build: path, size and sha256 of each
  $want = @{}
  foreach ($file in $facts.files.PSObject.Properties) { $want[$file.Name] = $file.Value }
  $result = @{ missing = @(); changed = @(); extra = @() }
  $seen = @{}
  if (Test-Path -LiteralPath $script:root) {
    foreach ($item in (Get-ChildItem -LiteralPath $script:root -Recurse -Force -File)) {
      $rel = $item.FullName.Substring($script:root.Length + 1).Replace('\', '/')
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

function Test-LibsAsked {
  # installer_bibliotheques.cmd of the installed suite, started as the pilot and asked what it would do
  # ("--dry-run --lang en": it prints its Python and the pip command, and runs nothing). What it printed is read and
  # judged by libs_asked.py, the same file on every system: the Python it names, what that Python says of itself AS
  # THE PILOT (marked "managed by another tool" or not, pip, its folder for the account) and where the command would
  # put the libraries: never in the installation folder. Nothing is installed; the network is cut
  $ended = Invoke-Pilot (Join-Path $script:root 'installer_bibliotheques.cmd') '--dry-run --lang en' 'libs' 300 $script:root
  Write-Host "installer_bibliotheques.cmd --dry-run ended with $ended"
  $said = Show-Console 'libs'
  if ($ended -ne 0) { Fault 'the script of the libraries, asked what it would do, did not end well'; return }
  $printed = Join-Path $Scratch 'libs.printed.txt'
  [IO.File]::WriteAllLines($printed, [string[]]@($said), (New-Object Text.UTF8Encoding($false)))
  $judge = Join-Path $here 'libs_asked.py'
  $named = @(& python $judge python $printed)
  # the Python the script names is started AS THE PILOT only, and only when it is a file named python*.exe
  $py = if ($LASTEXITCODE -eq 0 -and $named.Count -eq 1) { [string]$named[0] } else { '' }
  if (-not $py -or (Split-Path -Leaf $py) -notmatch '^python[0-9.]*\.exe$' -or -not (Test-Path -LiteralPath $py -PathType Leaf)) {
    Fault 'the script of the libraries did not name the Python it takes'
    return
  }
  $copy = Join-Path $Scratch 'libs_asked.py'
  Copy-Item -LiteralPath $judge -Destination $copy -Force
  $ended = Invoke-Pilot $py "-P `"$copy`" facts" 'libs-facts' 300 $Scratch
  if ($ended -ne 0) { Write-Host "the Python of the suite, asked its facts, ended with $ended" }
  & python $judge judge $printed (Get-Console 'libs-facts' 'out') $script:root $script:keep
  if ($LASTEXITCODE -ne 0) { Fault 'the script of the libraries, asked what it would do, is not judged good' }
  $tree = Show-Tree 'after the script of the libraries'
  if ($tree.missing.Count -or $tree.changed.Count -or $tree.extra.Count) { Fault 'asking the script of the libraries changed the installation folder' }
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

if ($Step -eq 'install') {
  Say 'The pilot: a standard account, made for this trial'
  Write-Host "signature of the package, as Windows reads it: $((Get-AuthenticodeSignature -LiteralPath $Package).Status)"
  New-Pilot
  if (-not (Read-PilotFolders)) { exit 1 }
  if ((Test-Path -LiteralPath $script:root) -or (Test-Path -LiteralPath $script:keep)) { Fault 'the account already has a folder of the suite before the installation' }

  Say 'msiexec /i, silent, as the pilot'
  $copy = Join-Path $Scratch 'suite.msi'
  Copy-Item -LiteralPath $Package -Destination $copy -Force
  $log = Join-Path $Scratch 'install.log'
  $ended = Invoke-Pilot (Join-Path $system 'msiexec.exe') "/i `"$copy`" /qn /norestart /l*v `"$log`"" 'install' 900
  Write-Host "msiexec ended with $ended"
  if ($ended -eq 1625) {
    # not a fault of the package: this Windows (a server) keeps Windows Installer from the standard accounts
    Fault 'this system forbids an installation by a standard account (msiexec 1625, a policy of the machine): the trial proves nothing here'
    exit 1
  }
  if ($ended -ne 0) {
    Show-Log $log
    Fault 'the installation failed'
    exit 1
  }

  # The verdict is on what the Windows Installer holds (the ergonomist's order, 29 Dec 2026): an installation of ONE
  # account. The line of the list of the applications was found on the side of the machine and not in the pilot's own
  # part of the registry (runs 52505828721 and 52508348205): known, not explained, so it is said at every run and
  # judged only on being a line of the Windows Installer
  Say 'What Windows registered'
  $found = Show-Registration $log
  $listed = Get-Listed
  $registered = $null
  if ($listed.there) {
    Write-Host "in the list of the applications of the pilot: $(Clean $listed.name), version $(Clean $listed.version)"
    $registered = @($listed.name, $listed.version)
  }
  else {
    Write-Host 'the pilot has no line of the list of the applications in his own part of the registry:'
    $said = Read-Pilot 'listed'
    foreach ($line in ($said | Select-Object -First 3)) { Write-Host "  reg: $(Clean $line)" }
  }
  foreach ($row in $found['rows']) {
    Write-Host "known, not explained: the line of the list of the applications is on the side of the machine ($($row['list'])), where every account of the station reads it"
    if ($row['WindowsInstaller'] -ne '1') { Fault 'the line on the side of the machine is not a line of the Windows Installer (no WindowsInstaller = 1)' }
    if ($null -eq $registered) { $registered = @($row['DisplayName'], $row['DisplayVersion']) }
    # the publisher a pilot reads in the list of his applications: the name the build wrote, sign for sign. Compared
    # here, in the registry itself: a line printed in this log loses the signs that are not Latin ones (its dash),
    # and what reg.exe writes for the second account goes through the code page of a console
    $same = [string]::Equals([string]$row['Publisher'], [string]$facts.publisher, [StringComparison]::Ordinal)
    Write-Host "the publisher on that line is the name the build wrote, sign for sign ($(([string]$facts.publisher).Length) signs): $same"
    if (-not $same) { Fault 'the publisher Windows registered is not the one of the build' }
  }
  if ($null -eq $registered) { Fault 'Windows lists the suite nowhere: neither for the pilot nor on the side of the machine' }
  elseif ($registered[0] -ne 'SOG Suite' -or $registered[1] -ne $facts.product_version) { Fault 'the name or the version Windows registered is not the one of the build' }
  if ($found['forMachine']) { Fault 'the Windows Installer keeps the suite for the whole machine (under S-1-5-18)' }
  if (@($found['assigned'] | Where-Object { $_ -ne 0 }).Count) { Fault 'the log of msiexec says an installation that is not of one account (Assignment is not 0)' }
  $his = Get-State $script:login
  $other = Get-State $null
  Write-Host "the Windows Installer says of the suite, to the pilot: $his; to the account of the machine, which is another account: $other (5: installed for the account that asks; 2: installed for another account; -1: not known)"
  if ($his -ne 5) { Fault 'the Windows Installer does not hold the suite as installed for the pilot' }
  # 2 is the answer of an installation of ONE account, seen from another (run 52505828721); 5 would be the whole machine
  if ($other -ne 2 -and $other -ne -1) { Fault 'another account of this machine has the suite, or the Windows Installer did not answer' }

  Say 'The installed files, against the list of the build'
  $tree = Show-Tree 'after the installation'
  if ($tree.missing.Count -or $tree.changed.Count -or $tree.extra.Count) { Fault 'the installed files are not the files of the build' }
  $marker = Join-Path $script:root $layout.marker
  if (-not (Test-Path -LiteralPath $marker) -or [IO.File]::ReadAllText($marker) -ne "windows`n") { Fault 'installed.txt does not say windows' } else { Write-Host 'installed.txt says: windows' }

  Say 'The entries of the Start menu of the pilot (the names of a system in English)'
  Test-Entries
}

if ($Step -eq 'upgrade') {
  # -Package and -Files: the following version, built for this trial only; -Older and -OlderFiles: the version of this
  # commit, which the steps before installed and started
  Say 'The pilot, and the two versions'
  if (-not $Older -or -not $OlderFiles) { Fault 'the step of the upgrade needs the older package and the list of its build'; exit 1 }
  if (-not (Use-Pilot)) { Fault 'the trial made no account: nothing is upgraded'; exit 1 }
  if (-not (Read-PilotFolders)) { exit 1 }
  $first = Get-ProductCode $Older
  $firstFacts = Get-Content -Raw -LiteralPath $OlderFiles -Encoding UTF8 | ConvertFrom-Json
  $follows = $facts.PSObject.Properties['trial_of']
  Write-Host "the older version: $(Clean ([string]$firstFacts.version)) (for Windows: $(Clean ([string]$firstFacts.product_version))); the following one, built for this trial only: $(Clean ([string]$facts.version)) (for Windows: $(Clean ([string]$facts.product_version)))"
  if ($first -eq $product -or $null -eq $follows -or [string]$follows.Value -cne [string]$firstFacts.version -or ([version]$facts.product_version) -le ([version]$firstFacts.product_version)) {
    Fault 'the two packages are not a version and the one built to follow it: nothing is upgraded'
    exit 1
  }
  $before = Get-State $script:login 'state-older' $first
  if ($before -ne 5) { Fault "the older version is not installed for the pilot (the Windows Installer says $before): nothing is upgraded"; exit 1 }
  if (-not (Test-Path -LiteralPath $script:keep)) { Fault 'the older version never started: the account has no folder of state to keep'; exit 1 }
  # the folder itself, before anything is read in it: a link there would make this script read elsewhere
  if (Test-KeepLink) { Fault 'the folder of what the suite keeps is a link: nothing is read through it, nothing is upgraded'; exit 1 }

  Say 'A file of the pilot in what the suite keeps, written by him'
  if (-not (Set-Witness) -or -not (Test-Witness)) { Fault 'the pilot could not write his file in the folder of what the suite keeps: nothing is upgraded'; exit 1 }
  $kept = Get-Kept
  Write-Host "$($kept.PSBase.Count) path(s) of the state of the account before the upgrade, the file of the pilot among them"

  Say 'msiexec /i of the following version, silent, as the pilot, over the older one'
  $copy = Join-Path $Scratch 'following.msi'
  Copy-Item -LiteralPath $Package -Destination $copy -Force
  $log = Join-Path $Scratch 'upgrade.log'
  $ended = Invoke-Pilot (Join-Path $system 'msiexec.exe') "/i `"$copy`" /qn /norestart /l*v `"$log`"" 'upgrade' 900
  Write-Host "msiexec ended with $ended"
  Show-Related $log
  if ($ended -ne 0) {
    Show-Log $log
    Fault 'the upgrade failed'
    exit 1
  }

  Say 'What the account holds after the upgrade'
  Test-Upgraded 'after the upgrade' $first $kept

  Say 'msiexec /i of the OLDER version over the following one: Windows must refuse it, and change nothing'
  # the sentence of the package in its four languages, as installer_texts.json writes it (French typography apart:
  # a no-break space is read as a space, in the sentence and in the log)
  $texts = (Get-Content -Raw -LiteralPath (Join-Path $here 'installer_texts.json') -Encoding UTF8 | ConvertFrom-Json).windows.cond_newer
  $sentences = [ordered]@{}
  foreach ($item in $texts.PSObject.Properties) { $sentences[[string]$item.Name] = ([string]$item.Value).Replace('[ProductName]', 'SOG Suite').Replace([string][char]0xA0, ' ') }
  $copy = Join-Path $Scratch 'older.msi'
  Copy-Item -LiteralPath $Older -Destination $copy -Force
  $refused = Test-Refused $copy 'refused' ''
  $spoken = if ($refused['spoken'].Count) { $refused['spoken'] -join ', ' } else { 'none' }
  Write-Host "msiexec /i of the older version ended with $($refused['ended']) (1603: the installation did not take place); the sentence of the package in its log, in the language Windows chose for the account: $spoken"
  Show-Related $refused['log']
  if ($refused['ended'] -ne 1603 -or -not $refused['spoken'].Count) { Show-Log $refused['log'] }
  if ($refused['ended'] -ne 1603) { Fault 'the older installer was not refused with 1603' }
  if (-not $refused['spoken'].Count) { Fault 'the log of the refusal does not carry the sentence of the package on a more recent version' }
  # the same refusal in each other language of the package, asked by its number: 1603 again, and the sentence of
  # that language as installer_texts.json writes it (read True in the three languages in run 52528654821, judged since)
  foreach ($item in @($firstFacts.languages.PSObject.Properties | Select-Object -Skip 1)) {
    $lang = [string]$item.Name
    if ($lang -notmatch '^[a-z]{2}$' -or "$($item.Value)" -notmatch '^[0-9]{4,5}$' -or -not $sentences.Contains($lang)) { Fault 'a language of the list of the build is not a language of the texts of the package'; continue }
    $forced = Test-Refused $copy "refused-$lang" "TRANSFORMS=:$([int]$item.Value) "
    Write-Host "asked in $lang (TRANSFORMS=:$([int]$item.Value)), msiexec ended with $($forced['ended']); the sentence of that language in its log: $($forced['spoken'] -contains $lang)"
    if ($forced['ended'] -ne 1603 -or -not ($forced['spoken'] -contains $lang)) {
      Show-Log $forced['log']
      Fault "asked in $lang, the older installer was not refused with 1603 and the sentence of the package in that language"
    }
  }

  Say 'What the account holds after the refusals: the same'
  Test-Upgraded 'after the older installer was refused' $first $kept
}

if ($Step -eq 'start') {
  # the job plays this step even when the step before it found a fault, as long as the files are the ones of the build
  Say 'The pilot, and the installed files before the start'
  if (-not (Use-Pilot)) { Fault 'the trial made no account: the suite is NOT started'; exit 1 }
  if (-not (Read-PilotFolders)) { exit 1 }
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
      Say 'The help of the launcher, through lancer.cmd, as the pilot'
      $lancer = Join-Path $script:root 'lancer.cmd'
      $ended = Invoke-Pilot $lancer '--help' 'help' 120 $script:root
      Write-Host "lancer.cmd --help ended with $ended"
      $said = Show-Console 'help'
      if (-not ($said -match '--page')) { Fault 'the help of the launcher does not name --page' }
      $tree = Show-Tree 'after the help'
      if ($tree.missing.Count -or $tree.changed.Count -or $tree.extra.Count) { Fault 'showing the help changed the installation folder' }
      Say 'The script of the optional libraries, asked what it would do (--dry-run: nothing is installed)'
      Test-LibsAsked
      Say 'The suite, started once as the pilot (no browser is opened)'
      $suite = Start-Pilot $lancer '--no-browser' 'launcher' $script:root
      & python (Join-Path $here 'trial_probe.py') windows
      $probe = $LASTEXITCODE
      # the network is read again with the suite running: still none
      if (-not (Get-Network)) { Fault 'a network came back while the suite was running' }
    }
  }
  finally {
    if ($null -ne $suite -and -not $suite.HasExited) {
      Write-Host 'the launcher was still running: stopped'
      Stop-Tree $suite
    }
    Stop-Programs $script:sid 'the pilot'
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
  # the route engine: the installer lays a module for x86_64. SHOWN, not judged here: this trial runs on the Arm image
  # (the only Windows 11), whose Python may not be able to load it; windows_engine_trial.ps1 judges the loading on x86_64
  $engine = @($said | Where-Object { $_ -match 'Moteur de route' } | Select-Object -First 1)
  if ($engine.Count) { Write-Host "  of its route engine, the console says: $(Clean ($engine[0] -replace '^.*?Moteur de route', 'Moteur de route'))" } else { Write-Host '  no line of the route engine on the console' }
  $faults = @($said | Where-Object { $_ -match '(?i)error|permission denied|traceback' })
  if ($faults.Count) {
    $faults | Select-Object -First 20 | ForEach-Object { Write-Host "  a fault: $(Clean $_)" }
    Fault 'the console of the launcher of the installed suite carries a fault'
  }
  else { Write-Host 'no line with the words error, Permission denied or Traceback' }

  Say 'The folder of what the suite keeps, in the account of the pilot'
  if (Test-Path -LiteralPath $script:keep) {
    # the walk that never enters a link (Get-Kept): names only, sorted
    $held = Get-Kept
    foreach ($name in ($held.PSBase.Keys | Sort-Object | Select-Object -First 200)) { Write-Host "  kept: $(Clean (Join-Path (Split-Path -Leaf $script:keep) $name))" }
  }
  else { Fault 'the launcher of the installed suite made no folder of state in the account' }

  Say 'What the start left in the installation folder'
  $tree = Show-Tree 'after the start'
  if ($tree.missing.Count -or $tree.changed.Count) { Fault 'a file of the package changed' }
  if ($tree.extra.Count) { Fault "the start wrote $($tree.extra.Count) path(s) under the installation folder" }
  Write-Host 'what the start wrote elsewhere in the account of the pilot is NOT judged here: Windows itself fills a new account'
}

if ($Step -eq 'remove') {
  if (-not (Use-Pilot)) {
    Say 'Nothing to remove'
    Write-Host 'the trial made no account on this machine: nothing was installed, nothing is removed'
    exit 0
  }
  try {
    if (Read-PilotFolders) {
      Say 'A second standard account of this machine, made for this step: what it gets of the suite of the pilot'
      $before = Get-State $script:login
      if ($before -eq 5) { Test-Neighbour }
      else { Write-Host "the Windows Installer does not hold the suite as installed for the pilot (it says $before): the second account is not made" }

      Say 'msiexec /x, silent, as the pilot'
      # counted by the walk that never enters a link (Get-Kept), before and after
      $kept = (Get-Kept).PSBase.Count
      $log = Join-Path $Scratch 'remove.log'
      $ended = Invoke-Pilot (Join-Path $system 'msiexec.exe') "/x $product /qn /norestart /l*v `"$log`"" 'remove' 900
      Write-Host "msiexec ended with $ended"
      if ($ended -eq 1605) {
        # Windows does not know the package: the installation of this run did not end, there is nothing to remove
        Fault 'Windows does not know the package (msiexec 1605): the installation did not end, nothing is removed'
      }
      elseif ($ended -ne 0) {
        Show-Log $log
        Fault 'the removal failed'
      }

      Say 'What is left'
      if (Test-Path -LiteralPath $script:root) {
        $left = @(Get-ChildItem -LiteralPath $script:root -Recurse -Force)
        $left | Select-Object -First 50 | ForEach-Object { Write-Host "  left: $(Clean $_.FullName.Substring($script:root.Length))" }
        Fault "the removal left the installation folder, with $($left.Count) path(s) in it"
      }
      else { Write-Host 'the installation folder is gone' }
      foreach ($entry in $layout.entries) {
        if (Test-Path -LiteralPath (Join-Path $script:menu ($entry.name.en + '.lnk'))) { Fault "the entry $($entry.name.en) is still in the Start menu" }
      }
      $still = 0
      if ((Get-Listed).there) { $still += 1; Fault 'Windows still lists the suite for this account' }
      foreach ($list in 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall', 'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall') {
        if (Test-Path -LiteralPath (Join-Path $list $product)) { $still += 1; Fault 'the removal left the line of the list of the applications on the side of the machine' }
      }
      $final = Get-State $script:login
      Write-Host "the Windows Installer says of the suite, to the pilot, after the removal: $final (-1: not known)"
      if ($final -eq 5) { Fault 'the Windows Installer still holds the suite as installed for the pilot' }
      if (-not $still) { Write-Host 'Windows no longer lists the suite, for the pilot or on the side of the machine; no entry of the Start menu is left' }
      $after = (Get-Kept).PSBase.Count
      Write-Host "$after path(s) of the state of the account stay in its own folder ($kept before the removal)"
      if ($after -ne $kept) { Fault 'the removal changed what the suite kept' }
    }
  }
  finally {
    Say 'The accounts of the trial, taken away'
    # the second account first; a fault there never keeps the account of the pilot on the machine
    try { Remove-Neighbour } catch { Fault "the second account could not be taken away: $(Clean $_.Exception.Message)" }
    Stop-Programs $script:sid 'the pilot'
    Remove-LocalUser -SID $script:sid
    Remove-Item -LiteralPath $made -Force
    if (@(Get-LocalUser | Where-Object { $_.Name -eq $PILOT }).Count) { Fault "the account $PILOT is still on the machine" } else { Write-Host "the account $PILOT is no longer on the machine" }
    # its folder stays on the machine, which is thrown away with the run: Windows may still hold files of it open
  }
}

exit $script:code
