# The Windows Installer of the system writes and reads the .msi of the installed suite (docs/technique/BUILD_FARM.md,
# section 13). Called by build_windows.py only. Nothing is installed, nothing is downloaded, no program is started:
# this script drives one object of Windows (WindowsInstaller.Installer) and reads and writes files of its work folder.
#   pack: <Work>\idt\<language>\*.idt (the tables, one set per language), <Work>\cab\suite.cab, <Work>\languages.txt
#         -> <Package>: the tables of the first language, the three others as language transforms, the cabinet.
#   dump: <Package> -> <Work>\dump\*.idt (every table, as text), <Work>\dump\<language id>\Shortcut.idt (the entries
#         once a language transform is applied) and <Work>\dump\info.txt (tables, streams, storages, summary).
param(
  [Parameter(Mandatory = $true)][ValidateSet('pack', 'dump')][string]$Mode,
  [Parameter(Mandatory = $true)][string]$Work,
  [Parameter(Mandatory = $true)][string]$Package
)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
$flags = [Reflection.BindingFlags]

function Get-Plain($values) {
  # an object of Windows handed from one function to another comes wrapped by PowerShell: the object itself is what a call takes
  $plain = New-Object object[] (@($values).Count)
  for ($n = 0; $n -lt $plain.Length; $n++) {
    $value = @($values)[$n]
    if ($null -ne $value) { $plain[$n] = $value.PSObject.BaseObject }
  }
  , $plain
}

function Invoke-Member($object, [string]$name, $with = @()) {
  $plain = Get-Plain @($object)
  , $plain[0].GetType().InvokeMember($name, $flags::InvokeMethod, $null, $plain[0], (Get-Plain $with))
}

function Get-Member-Value($object, [string]$name, $with = @()) {
  $plain = Get-Plain @($object)
  , $plain[0].GetType().InvokeMember($name, $flags::GetProperty, $null, $plain[0], (Get-Plain $with))
}

function Set-Member-Value($object, [string]$name, $with) {
  $plain = Get-Plain @($object)
  [void]$plain[0].GetType().InvokeMember($name, $flags::SetProperty, $null, $plain[0], (Get-Plain $with))
}

function New-Database($installer, [string]$folder, [string]$path) {
  # mode 3: a new database; every table comes from a text file of the folder
  $database = Invoke-Member $installer 'OpenDatabase' @($path, 3)
  foreach ($file in (Get-ChildItem -LiteralPath $folder -Filter '*.idt' | Sort-Object Name)) {
    [void](Invoke-Member $database 'Import' @($folder, $file.Name))
  }
  [void](Invoke-Member $database 'Commit')
  $database
}

function Add-Stream($installer, $database, [string]$table, [string]$name, [string]$file) {
  $view = Invoke-Member $database 'OpenView' @("INSERT INTO ``$table`` (``Name``, ``Data``) VALUES (?, ?)")
  $record = Invoke-Member $installer 'CreateRecord' @(2)
  Set-Member-Value $record 'StringData' @(1, $name)
  [void](Invoke-Member $record 'SetStream' @(2, $file))
  [void](Invoke-Member $view 'Execute' @($record))
  [void](Invoke-Member $view 'Close')
}

function Read-Names($database, [string]$table) {
  $view = Invoke-Member $database 'OpenView' @("SELECT ``Name`` FROM ``$table``")
  [void](Invoke-Member $view 'Execute')
  $names = @()
  while ($true) {
    $record = Invoke-Member $view 'Fetch'
    if ($null -eq $record) { break }
    $names += (Get-Member-Value $record 'StringData' @(1))
  }
  [void](Invoke-Member $view 'Close')
  , $names
}

$installer = New-Object -ComObject WindowsInstaller.Installer
if ($Mode -eq 'pack') {
  $languages = @(Get-Content -LiteralPath (Join-Path $Work 'languages.txt') | Where-Object { $_ } | ForEach-Object { , ($_ -split "`t") })
  $made = Join-Path $Work 'made'
  New-Item -ItemType Directory -Path $made | Out-Null
  $first = Join-Path $made 'first.msi'
  $base = New-Database $installer (Join-Path $Work ('idt\' + $languages[0][0])) $first
  $transforms = @()
  foreach ($language in $languages[1..($languages.Count - 1)]) {
    $other = New-Database $installer (Join-Path $Work ('idt\' + $language[0])) (Join-Path $made ($language[0] + '.msi'))
    $transform = Join-Path $made ($language[1] + '.mst')
    # what must be changed in the first language to get this one: texts, and nothing else
    if (-not (Invoke-Member $other 'GenerateTransform' @($base, $transform))) { throw "the language $($language[0]) differs in nothing from the first one" }
    [void](Invoke-Member $other 'CreateTransformSummaryInfo' @($base, $transform, 0, 0))
    $transforms += , @($language[1], $transform)
    [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($other)
  }
  foreach ($transform in $transforms) { Add-Stream $installer $base '_Storages' $transform[0] $transform[1] }
  Add-Stream $installer $base '_Streams' 'suite.cab' (Join-Path $Work 'cab\suite.cab')
  [void](Invoke-Member $base 'Commit')
  [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($base)
  [GC]::Collect()
  [GC]::WaitForPendingFinalizers()
  Copy-Item -LiteralPath $first -Destination $Package -Force
  Write-Output ("msi_pack: {0} tables, {1} language transforms, one cabinet" -f (Get-ChildItem -LiteralPath (Join-Path $Work ('idt\' + $languages[0][0])) -Filter '*.idt' | Where-Object { $_.Name -notlike '_*' }).Count, $transforms.Count)
}
else {
  $out = Join-Path $Work 'dump'
  New-Item -ItemType Directory -Path $out | Out-Null
  $database = Invoke-Member $installer 'OpenDatabase' @($Package, 0)
  $lines = @()
  foreach ($table in (Read-Names $database '_Tables')) {
    [void](Invoke-Member $database 'Export' @($table, $out, "$table.idt"))
    $lines += "table`t$table"
  }
  foreach ($name in (Read-Names $database '_Streams')) { $lines += "stream`t$name" }
  $storages = Read-Names $database '_Storages'
  foreach ($name in $storages) { $lines += "storage`t$name" }
  $summary = Get-Member-Value $database 'SummaryInformation' @(0)
  foreach ($id in 1..19) {
    $value = Get-Member-Value $summary 'Property' @($id)
    if ($null -ne $value) { $lines += "summary`t$id`t$value" }
  }
  [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($summary)
  [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($database)
  # each language transform, applied to a copy of the package: what the entries are named then
  foreach ($name in $storages) {
    $copy = Join-Path $out "$name.msi"
    Copy-Item -LiteralPath $Package -Destination $copy
    $translated = Invoke-Member $installer 'OpenDatabase' @($copy, 1)
    [void](Invoke-Member $translated 'ApplyTransform' @(":$name", 0))
    $folder = Join-Path $out $name
    New-Item -ItemType Directory -Path $folder | Out-Null
    foreach ($table in 'Shortcut', 'Property') { [void](Invoke-Member $translated 'Export' @($table, $folder, "$table.idt")) }
    [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($translated)
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
    Remove-Item -LiteralPath $copy
  }
  [IO.File]::WriteAllLines((Join-Path $out 'info.txt'), [string[]]$lines, (New-Object Text.UTF8Encoding($false)))
}
