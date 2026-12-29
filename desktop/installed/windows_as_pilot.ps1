# One program started as the pilot of the Windows trial (docs/technique/BUILD_FARM.md, section 13). Called by
# windows_trial.ps1 only, under a standard account that trial made on a machine of the farm (the pilot, or the second
# account that asks what another account of the station gets); it is the first program of that account, and it
# starts the one the order names (msiexec, lancer.cmd, a read of Windows).
#   powershell -File windows_as_pilot.ps1 <order.json>     { "file", "arguments", "folder", "out", "err" }
# The program is started as a Start menu entry starts lancer.cmd, through the command interpreter of Windows, with no
# keyboard behind it and its console in the two files the order names.
# A program started under another account may still carry the variables of the account that started it (its folders,
# its PATH). So the environment is built again here, as a session of the pilot would have it: what Windows keeps for
# the machine, then for this account, then the folders of this account, ASKED to Windows and not read in a variable.
# The script installs nothing, downloads nothing and reaches no site.
param([Parameter(Mandatory = $true)][string]$Order)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
# the two accounts the trial makes, and no other: a closed list, written here
$ACCOUNTS = 'sogpilot', 'sogneighbour'

$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$name = $identity.Name.Split('\')[-1]
$admin = (New-Object Security.Principal.WindowsPrincipal $identity).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
# only an account of the trial, and only as a standard account: never the account of a person, never an administrator
if ($ACCOUNTS -notcontains $name -or $admin) { Write-Output 'windows_as_pilot: an account of the trial only, without administrator rights'; exit 2 }

$mine = [Environment]::GetFolderPath('UserProfile')
$local = [Environment]::GetFolderPath('LocalApplicationData')
$roaming = [Environment]::GetFolderPath('ApplicationData')
if (-not $mine -or (Split-Path -Leaf $mine) -ne $name -or -not $local.StartsWith($mine + '\') -or -not $roaming.StartsWith($mine + '\')) {
  Write-Output 'windows_as_pilot: Windows does not give this account folders of its own'
  exit 2
}

$asked = Get-Content -Raw -LiteralPath $Order -Encoding UTF8 | ConvertFrom-Json
$start = New-Object Diagnostics.ProcessStartInfo
$start.FileName = Join-Path ([Environment]::GetFolderPath('System')) 'cmd.exe'
# "/s /c" and one pair of quotes around the whole line: what stands inside is read as it is written
$start.Arguments = '/d /s /c ""{0}" {1} > "{2}" 2> "{3}" < NUL"' -f [string]$asked.file, [string]$asked.arguments, [string]$asked.out, [string]$asked.err
$start.WorkingDirectory = [string]$asked.folder
$start.UseShellExecute = $false
$start.CreateNoWindow = $true

# what every account of the machine has, kept as this process got it; everything else is dropped. From here on, only
# calls to Windows: no command of PowerShell that could need a variable just dropped
$kept = @{}
foreach ($same in 'SystemRoot', 'SystemDrive', 'ProgramFiles', 'ProgramFiles(x86)', 'ProgramW6432', 'CommonProgramFiles', 'CommonProgramFiles(x86)',
  'CommonProgramW6432', 'ProgramData', 'ALLUSERSPROFILE', 'PUBLIC', 'COMPUTERNAME') {
  $value = [Environment]::GetEnvironmentVariable($same)
  if ($value) { $kept[$same] = $value }
}
foreach ($old in @([Environment]::GetEnvironmentVariables().Keys)) { try { [Environment]::SetEnvironmentVariable([string]$old, $null) } catch { } }
foreach ($same in @($kept.Keys)) { [Environment]::SetEnvironmentVariable($same, $kept[$same]) }
# the folders first: the values Windows keeps are written with them (%USERPROFILE%)
$own = @{ USERPROFILE = $mine; HOMEDRIVE = $mine.Substring(0, 2); HOMEPATH = $mine.Substring(2); LOCALAPPDATA = $local; APPDATA = $roaming
  USERNAME = $name; USERDOMAIN = [string]$kept['COMPUTERNAME']
}
foreach ($key in @($own.Keys)) { [Environment]::SetEnvironmentVariable($key, $own[$key]) }
$path = ''
foreach ($scope in 'Machine', 'User') {
  $values = [Environment]::GetEnvironmentVariables($scope)
  foreach ($key in @($values.Keys)) {
    $value = [string]$values[$key]
    if ([string]::Equals([string]$key, 'Path', [StringComparison]::OrdinalIgnoreCase)) { if ($value) { $path = ($path + ';' + $value).Trim(';') } }
    elseif (-not $own.ContainsKey([string]$key)) { [Environment]::SetEnvironmentVariable([string]$key, $value) }
  }
}
[Environment]::SetEnvironmentVariable('Path', $path)

$program = [Diagnostics.Process]::Start($start)
$program.WaitForExit()
exit $program.ExitCode
