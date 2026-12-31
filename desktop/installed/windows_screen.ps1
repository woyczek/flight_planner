# What Windows SHOWS when the installer is opened as a pilot opens a file he took with a browser (docs/technique/
# BUILD_FARM.md, section 13). A READING, on a machine of the farm thrown away with the run: nothing is judged but
# one thing, that the suite is NOT installed at the end (this script never answers a window).
#   1. reads what the session of the job is (a desktop or none) and the settings of Windows that decide what is
#      shown; changes none
#   2. copies the installer into a folder of the account and writes on the copy the mark a browser writes on a
#      file it took (the stream Zone.Identifier, zone 3: the internet). The mark is ADDED: nothing here removes a
#      mark or a protection, and nothing here is a way round one
#   3. opens the copy as a double-click does (the shell opens it), from a program of its own, so that a window of
#      Windows that waits for an answer holds that program and not this script
#   4. at three moments: every visible window (title, class, program), the words and the buttons of the ones that
#      appeared (read by UI Automation, as a screen reader does), a picture of the screen, and a picture of each
#      window that appeared, asked from the window itself (the screen of the machine may be covered by something
#      else: in the first run the four pictures of the screen had the same size, with a window of Windows open)
#   5. NEVER clicks, never sends a key. Stops the programs IT started, and no other; then the suite must not be
#      installed
# The account is the account of the machine, an administrator, on an image of GitHub in English: what is read is
# the screen of THAT machine. It is not proved to be the screen of a pilot's Windows, and it is never an advice.
# The script downloads nothing; Windows itself may ask its own service about the file.
param(
  [Parameter(Mandatory = $true)][string]$Package,
  [Parameter(Mandatory = $true)][string]$Out
)
Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') { Write-Host 'windows_screen: a machine of the build farm only, never a workstation'; exit 2 }
$script:code = 0

function Say([string]$text) { Write-Host ''; Write-Host "== $text" }
function Fault([string]$text) { Write-Host "::error::$text"; $script:code = 1 }
# what a window or a setting says, before it is printed: one line, printable ASCII and Latin letters, cut
function Clean([string]$text, [int]$most = 200) {
  if ($null -eq $text) { return '' }
  $one = ($text -replace '[\r\n\t]+', ' ') -replace '[^\x20-\x7E\u00A0-\u024F\u2018\u2019\u201C\u201D]', '?'
  if ($one.Length -gt $most) { return $one.Substring(0, $most) + ' (cut)' }
  return $one
}

Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
public static class SogWindows {
  public delegate bool Each(IntPtr window, IntPtr more);
  [DllImport("user32.dll")] static extern bool EnumWindows(Each each, IntPtr more);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr window);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr window, StringBuilder text, int most);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr window, StringBuilder text, int most);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr window, out uint program);
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr window, out Box box);
  [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr window, IntPtr surface, uint how);
  [StructLayout(LayoutKind.Sequential)] public struct Box { public int Left, Top, Right, Bottom; }
  // the size of a window, and its own drawing asked from it (2: the whole content): nothing is sent to the window
  public static int[] Size(IntPtr window) {
    Box box;
    if (!GetWindowRect(window, out box)) return new int[] { 0, 0 };
    return new int[] { box.Right - box.Left, box.Bottom - box.Top };
  }
  public static bool Draw(IntPtr window, IntPtr surface) { return PrintWindow(window, surface, 2); }
  public static List<string[]> Visible() {
    var found = new List<string[]>();
    EnumWindows(delegate(IntPtr window, IntPtr more) {
      if (!IsWindowVisible(window)) return true;
      var title = new StringBuilder(512);
      var kind = new StringBuilder(256);
      GetWindowText(window, title, title.Capacity);
      GetClassName(window, kind, kind.Capacity);
      uint program;
      GetWindowThreadProcessId(window, out program);
      found.Add(new string[] { window.ToInt64().ToString(), title.ToString(), kind.ToString(), program.ToString() });
      return true;
    }, IntPtr.Zero);
    return found;
  }
}
'@

function Get-Windows {
  $list = @()
  foreach ($w in [SogWindows]::Visible()) {
    $name = ''
    try { $name = (Get-Process -Id ([int]$w[3]) -ErrorAction Stop).ProcessName } catch { $name = '?' }
    $list += [pscustomobject]@{ Handle = [int64]$w[0]; Title = $w[1]; Kind = $w[2]; Program = [int]$w[3]; Name = $name }
  }
  return ,$list
}

# the words of a window, as a screen reader gets them: the kind of each control and its name. Read, never acted on
function Read-Words($window) {
  try {
    $root = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]$window.Handle)
    $all = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
    $n = 0
    foreach ($e in $all) {
      $name = Clean $e.Current.Name 300
      if ($name -eq '') { continue }
      $kind = $e.Current.ControlType.ProgrammaticName -replace '^ControlType\.', ''
      Write-Host ("      {0}: {1}" -f (Clean $kind 40), $name)
      $n++
      if ($n -ge 60) { Write-Host '      (sixty controls shown, the rest not)'; break }
    }
    if ($n -eq 0) { Write-Host '      no control of this window gives a name' }
  } catch {
    Write-Host ("      its words could not be read: {0}" -f (Clean $_.Exception.Message))
  }
}

function Save-Screen([string]$name) {
  try {
    $bounds = [System.Windows.Forms.SystemInformation]::VirtualScreen
    $picture = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height
    $pen = [System.Drawing.Graphics]::FromImage($picture)
    $pen.CopyFromScreen($bounds.Left, $bounds.Top, 0, 0, $picture.Size)
    $path = Join-Path $Out $name
    $picture.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $pen.Dispose(); $picture.Dispose()
    # the first signs of its SHA-256: two pictures with the same signs are the same picture
    Write-Host ("   picture of the screen: {0}, {1} x {2}, {3} bytes, SHA-256 {4}" -f $name, $bounds.Width, $bounds.Height, (Get-Item -LiteralPath $path).Length, (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.Substring(0, 16).ToLower())
    return $true
  } catch {
    Write-Host ("   no picture ({0}): {1}" -f $name, (Clean $_.Exception.Message))
    return $false
  }
}

# the picture of ONE window, drawn by the window itself: it does not depend on what covers the screen
function Save-Window($window, [string]$name) {
  try {
    $size = [SogWindows]::Size([IntPtr]$window.Handle)
    if ($size[0] -lt 8 -or $size[1] -lt 8 -or $size[0] -gt 4096 -or $size[1] -gt 4096) { Write-Host ("      no picture of this window: its size is {0} x {1}" -f $size[0], $size[1]); return $false }
    $picture = New-Object System.Drawing.Bitmap $size[0], $size[1]
    $pen = [System.Drawing.Graphics]::FromImage($picture)
    $surface = $pen.GetHdc()
    $drawn = [SogWindows]::Draw([IntPtr]$window.Handle, $surface)
    $pen.ReleaseHdc($surface)
    $path = Join-Path $Out $name
    $picture.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $pen.Dispose(); $picture.Dispose()
    Write-Host ("      picture of this window: {0}, {1} x {2}, {3} bytes, SHA-256 {4}; the window drew itself: {5}" -f $name, $size[0], $size[1], (Get-Item -LiteralPath $path).Length, (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.Substring(0, 16).ToLower(), $drawn)
    return $true
  } catch {
    Write-Host ("      no picture of this window: {0}" -f (Clean $_.Exception.Message))
    return $false
  }
}

function Read-Setting([string]$key, [string]$name) {
  try {
    $value = (Get-ItemProperty -LiteralPath $key -Name $name -ErrorAction Stop).$name
    Write-Host ("   {0} \ {1} = {2}" -f $key, $name, (Clean ([string]$value) 80))
  } catch {
    Write-Host ("   {0} \ {1}: not set" -f $key, $name)
  }
}

New-Item -ItemType Directory -Force -Path $Out | Out-Null
$pictures = 0

Say 'The session of this job'
$os = Get-CimInstance Win32_OperatingSystem
Write-Host ("   Windows: {0}, build {1}, language {2}" -f (Clean $os.Caption), (Clean $os.BuildNumber 20), (Clean (Get-Culture).Name 20))
Write-Host ("   processor: {0}" -f (Clean $env:PROCESSOR_ARCHITECTURE 20))
Write-Host ("   session number: {0}; interactive: {1}" -f (Get-Process -Id $PID).SessionId, [Environment]::UserInteractive)
$admin = (New-Object Security.Principal.WindowsPrincipal ([Security.Principal.WindowsIdentity]::GetCurrent())).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Write-Host ("   the account is an administrator: {0} (a pilot's account may not be)" -f $admin)
try {
  Add-Type -AssemblyName System.Windows.Forms
  Add-Type -AssemblyName System.Drawing
  Add-Type -AssemblyName UIAutomationClient
  Add-Type -AssemblyName UIAutomationTypes
  $screen = [System.Windows.Forms.SystemInformation]::VirtualScreen
  Write-Host ("   screen: {0} x {1}" -f $screen.Width, $screen.Height)
} catch {
  Write-Host ("   the screen could not be asked: {0}" -f (Clean $_.Exception.Message))
}

Say 'The settings of Windows that decide what is shown (read, none changed)'
Read-Setting 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer' 'SmartScreenEnabled'
Read-Setting 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\System' 'EnableSmartScreen'
Read-Setting 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\System' 'ShellSmartScreenLevel'
Read-Setting 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Policies\Attachments' 'SaveZoneInformation'
Read-Setting 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\Attachments' 'SaveZoneInformation'
Read-Setting 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Policies\Associations' 'LowRiskFileTypes'
Read-Setting 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System' 'EnableLUA'
Read-Setting 'HKLM:\SYSTEM\CurrentControlSet\Control\CI\Policy' 'VerifiedAndReputablePolicyState'

Say 'The installer, copied where a browser puts it, with the mark of a file taken from the internet'
$folder = Join-Path $env:USERPROFILE 'Downloads'
New-Item -ItemType Directory -Force -Path $folder | Out-Null
$copy = Join-Path $folder (Split-Path -Leaf $Package)
Copy-Item -LiteralPath $Package -Destination $copy -Force
# the mark is ADDED, as a browser adds it; the file of the run carries none
Set-Content -LiteralPath $copy -Stream Zone.Identifier -Value "[ZoneTransfer]`r`nZoneId=3"
$mark = (Get-Content -LiteralPath $copy -Stream Zone.Identifier) -join ' | '
Write-Host ("   {0}, {1} bytes; its mark: {2}" -f (Split-Path -Leaf $copy), (Get-Item -LiteralPath $copy).Length, (Clean $mark 80))
$signature = Get-AuthenticodeSignature -LiteralPath $copy
Write-Host ("   its signature, as Windows reads it: {0}" -f (Clean ([string]$signature.Status) 40))

Say 'Before it is opened'
$before = Get-Windows
foreach ($w in $before) { Write-Host ("   window: [{0}] class {1}, program {2}" -f (Clean $w.Title 120), (Clean $w.Kind 60), (Clean $w.Name 40)) }
if ($before.Count -eq 0) { Write-Host '   no visible window: this session may have no desktop' }
if (Save-Screen 'screen-0-before.png') { $pictures++ }
$known = @{}
foreach ($w in $before) { $known[[string]$w.Handle] = $true }
$installersBefore = @(Get-Process -Name msiexec -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })

Say 'Opened as a double-click opens it (the shell), by a program of its own'
# the path goes to the child in a variable of the environment, never pasted in a command. Its console is not hidden:
# a hidden first window could hide the window of Windows this trial is here to read
$env:SOG_SCREEN_FILE = $copy
$child = Start-Process -FilePath (Join-Path $PSHOME 'powershell.exe') -PassThru -ArgumentList @(
  '-NoProfile', '-NonInteractive', '-Command', 'Start-Process -FilePath $env:SOG_SCREEN_FILE')
Write-Host ("   the program that opens it: number {0}" -f $child.Id)

foreach ($moment in @(@(8, 'screen-1-after-8s.png'), @(12, 'screen-2-after-20s.png'), @(25, 'screen-3-after-45s.png'))) {
  Start-Sleep -Seconds $moment[0]
  Say ("After the opening: {0}" -f ($moment[1] -replace '^screen-\d-after-|\.png$', ''))
  $now = Get-Windows
  $new = @($now | Where-Object { -not $known.ContainsKey([string]$_.Handle) })
  if ($new.Count -eq 0) { Write-Host '   no window appeared since the installer was opened' }
  $n = 0
  foreach ($w in $new) {
    Write-Host ("   NEW window: [{0}] class {1}, program {2}" -f (Clean $w.Title 120), (Clean $w.Kind 60), (Clean $w.Name 40))
    Read-Words $w
    # the console of the program that opens the file is not a window of Windows about the file: no picture of it
    if ($w.Kind -ne 'ConsoleWindowClass' -and $n -lt 4) {
      $n++
      if (Save-Window $w (($moment[1] -replace '^screen-', 'window-') -replace '\.png$', ("-{0}.png" -f $n))) { $pictures++ }
    }
  }
  if (Save-Screen $moment[1]) { $pictures++ }
}

Say 'Nothing was answered: the programs this script started are stopped, and no other'
# what the opening started: the programs whose parent is the program that opened the file (the installer of Windows
# when the shell started it). The service of Windows Installer, which is not this script's, is left alone
$started = @(Get-CimInstance Win32_Process -Filter ("ParentProcessId = {0}" -f $child.Id) -ErrorAction SilentlyContinue)
foreach ($p in $started) {
  Write-Host ("   {0}, number {1}, started by the opening: stopped" -f (Clean $p.Name 40), $p.ProcessId)
  try { Stop-Process -Id $p.ProcessId -Force -ErrorAction Stop } catch { Write-Host ("   it could not be stopped: {0}" -f (Clean $_.Exception.Message)) }
}
$others = @(Get-Process -Name msiexec -ErrorAction SilentlyContinue | Where-Object { $installersBefore -notcontains $_.Id -and @($started | ForEach-Object { $_.ProcessId }) -notcontains $_.Id })
foreach ($p in $others) { Write-Host ("   msiexec number {0} also appeared since (the service of Windows Installer): left alone" -f $p.Id) }
if (-not $child.HasExited) {
  Write-Host ("   the program that opened it, number {0}, still waits (a window of Windows holds it): stopped" -f $child.Id)
  try { Stop-Process -Id $child.Id -Force -ErrorAction Stop } catch { Write-Host ("   it could not be stopped: {0}" -f (Clean $_.Exception.Message)) }
} else {
  Write-Host ("   the program that opened it ended by itself, code {0}" -f $child.ExitCode)
}
Start-Sleep -Seconds 3

Say 'The suite must not be installed: no window was answered'
$root = Join-Path $env:LOCALAPPDATA 'Programs\SOG Suite'
if (Test-Path -LiteralPath $root) { Fault "the folder of the suite exists after a trial that answers no window: $root" } else { Write-Host '   no folder of the suite in the account' }
$listed = @(Get-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*' -ErrorAction SilentlyContinue | Where-Object { $_.PSObject.Properties['DisplayName'] -and $_.DisplayName -like 'SOG*' })
if ($listed.Count -gt 0) { Fault 'Windows lists the suite among the applications of the account after a trial that answers no window' } else { Write-Host '   Windows lists no application of the suite for the account' }
Remove-Item -LiteralPath $copy -Force -ErrorAction SilentlyContinue

Say 'What this reading is'
Write-Host ("   {0} picture(s) kept in the artifact of the job; the words above are what the windows gave." -f $pictures)
Write-Host '   It is the screen of a machine of GitHub (an administrator account, an image in English), read once.'
Write-Host '   No window was answered: what Windows shows AFTER an answer was not read.'
Write-Host '   It does not prove what a pilot sees on his own Windows, and it is not an advice to him.'
exit $script:code
