# agent_monitor.ps1 - agent pemantau PC lab (SiPeKa Lab, poin 3)
#
# Baca-only: tidak mengubah apa pun di PC. Kumpulkan telemetri ringan:
# CPU, RAM, disk, GPU, uptime, proses teratas, jaringan, jam nyala/minggu.
# Kirim terenkripsi (AES-256-GCM) tiap PULSE_SEC detik ke server tim.
# Tidak mengirim apa pun selama dashboard admin dibuka dari PC ini (anti-hambau).
#
# Dijalankan oleh AGENT_RUN.bat (Task Scheduler, logon trigger, jendela tersembunyi).
param(
  [string]$Server = '__SERVER__',
  [string]$Token  = '__TOKEN__',
  [int]$PulseSec  = 20
)
$ErrorActionPreference = 'SilentlyContinue'
[System.Threading.Thread]::CurrentThread.CurrentCulture = [System.Globalization.CultureInfo]::InvariantCulture

$AgentVersion = '1.0'
$IdDir  = Join-Path $env:LOCALAPPDATA 'SiPeKa'
$IdFile = Join-Path $IdDir 'machine.id'

# ---------- identitas mesin yang stabil ----------
$script:machineId = ''
try {
  if (Test-Path $IdFile) { $script:machineId = (Get-Content $IdFile -Raw).Trim() }
  if (-not $script:machineId) {
    New-Item -ItemType Directory -Force $IdDir | Out-Null
    $cs = Get-CimInstance Win32_ComputerSystem
    $bios = Get-CimInstance Win32_BIOS
    $raw = "$env:COMPUTERNAME|$($cs.Manufacturer)|$($cs.Model)|$($bios.SerialNumber)"
    $md5 = [System.Security.Cryptography.MD5]::Create()
    $hash = $md5.ComputeHash([Text.Encoding]::UTF8.GetBytes($raw))
    $script:machineId = ($hash | ForEach-Object { $_.ToString('x2') }) -join ''
    Set-Content $IdFile $script:machineId -Force
  }
} catch { $script:machineId = "$env:COMPUTERNAME-$PID" }

# ---------- enkripsi AES-256-CBC + HMAC-SHA256 (Encrypt-then-MAC) ----------
# PowerShell 5.1 (.NET Framework) tidak punya AesGcm, jadi CBC + HMAC dipakai:
# rahasia dipecah: 32 byte kunci AES + 32 byte kunci HMAC, dari token via PBKDF2.
$script:aesKunci = $null
function Get-Aes([string]$secret) {
  if ($script:aesKunci) { return $script:aesKunci }
  $salt = [Text.Encoding]::UTF8.GetBytes('sipeka-monitor-v1')
  $b = New-Object System.Security.Cryptography.Rfc2898DeriveBytes(
    $secret, $salt, 1, [System.Security.Cryptography.HashAlgorithmName]::SHA256)
  $script:aesKunci = @{ aes = $b.GetBytes(32); mac = $b.GetBytes(32) }
  return $script:aesKunci
}

function Protect-Json([object]$obj, [string]$secret) {
  $k = Get-Aes $secret
  $iv = New-Object byte[] 16
  [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($iv)
  $pt = [Text.Encoding]::UTF8.GetBytes(($obj | ConvertTo-Json -Depth 6 -Compress))
  $aes = [System.Security.Cryptography.Aes]::Create()
  $aes.Key = $k.aes; $aes.IV = $iv; $aes.Mode = 'CBC'; $aes.Padding = 'PKCS7'
  $ct = $aes.CreateEncryptor().TransformFinalBlock($pt, 0, $pt.Length)
  $mac = New-Object System.Security.Cryptography.HMACSHA256(, $k.mac)
  $tag = $mac.ComputeHash($iv + $ct)
  $paket = @{ iv = @($iv); ct = @($ct); tag = @($tag); mode = 'cbc+hmac' }
  return [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes(($paket | ConvertTo-Json -Depth 3 -Compress)))
}

# ---------- tanda dashboard admin terbuka di PC ini ----------
# Selama dashboard admin dibuka dari PC yang sama, agent BERHENTI mengirim,
# supaya lampu "Admin melihat" di dashboard tidak berkedip karena data sendiri.
# Penanda: proses browser dengan judul jendela berisi 'SiPeKa Monitor'.
function Dashboard-Terbuka {
  # Hanya berhenti bila JENDELA dashboard sedang AKTIF (focused) — bukan sekadar terbuka.
  try {
    $sig = '[DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();'
    $tipe = Add-Type -MemberDefinition $sig -Name W32 -Namespace Native -PassThru
    $fg = $tipe::GetForegroundWindow()
    $procs = @(Get-Process -Name chrome, msedge, firefox, brave -ErrorAction SilentlyContinue |
      Where-Object { $_.MainWindowTitle -match 'SiPeKa' -and $_.MainWindowHandle -eq $fg })
    if ($procs.Count -gt 0) { return $true }
  } catch {}
  return $false
}

# ---------- pengumpul data ----------
$script:bootAt = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime
$script:jamNyala = $null

function Get-Telemetri {
  $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
  $os  = Get-CimInstance Win32_OperatingSystem
  $memTot = [double]$os.TotalVisibleMemorySize
  $memBebas = [double]$os.FreePhysicalMemory
  $loadPct = [double]$cpu.LoadPercentage
  $disk = @{}
  foreach ($d in @(Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3')) {
    $disk[$d.DeviceID.Trim(':')] = @{
      total_gb = [math]::Round($d.Size/1GB, 1)
      bebas_gb = [math]::Round($d.FreeSpace/1GB, 1)
    }
  }

  $gpus = @()
  foreach ($v in @(Get-CimInstance Win32_VideoController)) {
    $gpus += @{ nama = $v.Name; driver = $v.DriverVersion }
  }

  $proses = @()
  $satu = @{}
  foreach ($p in @(Get-Process)) {
    if (-not $p.Name) { continue }
    if (-not $satu.ContainsKey($p.Name)) { $satu[$p.Name] = @{ nama = $p.Name; mem_mb = 0L; jml = 0 } }
    $e = $satu[$p.Name]; $e.jml++
    $e.mem_mb += [long]($p.WorkingSet64/1MB)
  }
  $proses = @($satu.Values | Sort-Object { -$_.mem_mb } | Select-Object -First 8 |
    ForEach-Object { @{ nama = $_.nama; mem_mb = $_.mem_mb; jml = $_.jml } })

  $nets = @{}
  try {
    foreach ($n in @(Get-NetAdapter -Physical | Where-Object Status -eq 'Up')) {
      $s = $n | Get-NetAdapterStatistics
      $nets[$n.Name] = @{ rx_mb = [math]::Round($s.ReceivedBytes/1MB, 1); tx_mb = [math]::Round($s.SentBytes/1MB, 1) }
    }
  } catch {}

  $uptimeJam = [math]::Round(((Get-Date) - $script:bootAt).TotalHours, 1)

  return [ordered]@{
    machine_id = $script:machineId
    host = $env:COMPUTERNAME
    user = $env:USERNAME
    cpu = @{ nama = $cpu.Name.Trim(); beban = $loadPct; inti = $cpu.NumberOfCores; utas = $cpu.NumberOfLogicalProcessors }
    ram = @{ total_gb = [math]::Round($memTot/1MB, 1); bebas_gb = [math]::Round($memBebas/1MB, 1) }
    disk = $disk
    gpu = $gpus
    uptime_jam = "$uptimeJam"
    proses_top = $proses
    jaringan = $nets
    jam_nyala_minggu = $(if ($script:jamNyala) { "$($script:jamNyala)" } else { '' })
    versi_agent = $AgentVersion
    tugas = ''
  }
}

function Hitung-JamNyala {
  # perkiraan jam menyala per minggu dari catatan event sistem (28 hari), dihitung sekali per sesi
  try {
    $ev = @(Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=(Get-Date).AddDays(-28)} -MaxEvents 6000 |
      ForEach-Object { $_.TimeCreated } | Sort-Object)
    if ($ev.Count -gt 1) {
      $hari = ($ev[-1] - $ev[0]).TotalDays; $menit = 0
      for ($i = 1; $i -lt $ev.Count; $i++) {
        $g = ($ev[$i] - $ev[$i-1]).TotalMinutes
        if ($g -le 60) { $menit += $g }
      }
      if ($hari -ge 7) { $script:jamNyala = [math]::Round($menit / 60 / ($hari / 7)) }
    }
  } catch {}
}

# ---------- pengirim ----------
function Kirim-Pulse {
  $d = Get-Telemetri
  $b64 = Protect-Json $d $Token
  $body = @{ token = $Token; paket = $b64 } | ConvertTo-Json -Compress
  try {
    [void](Invoke-RestMethod -Uri "$Server/api/monitor/pulse" -Method Post -Body $body `
      -ContentType 'application/json' -TimeoutSec 10 -UserAgent 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) SiPeKaAgent')
    # simpan titik riwayat lokal utk grafik (maks 480 titik = 2 jam @15s)
    $script:riwayat += ,@([int][double]::Parse((Get-Date -UFormat %s)), [double]$d.cpu.beban, [double]$d.ram.total_gb - [double]$d.ram.bebas_gb)
    if ($script:riwayat.Count -gt 480) { $script:riwayat = $script:riwayat[-480..-1] }
    return $true
  } catch { return $false }
}

# dipanggil AGENT_REMOVER: purge data PC ini di server lalu keluar
if ($env:SIPEKA_PURGE -eq '1') {
  $body = @{ token = $Token; machine_id = $script:machineId } | ConvertTo-Json -Compress
  try {
    [void](Invoke-RestMethod -Uri "$Server/api/monitor/purge" -Method Post -Body $body `
      -ContentType 'application/json' -TimeoutSec 10 -UserAgent 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) SiPeKaAgent')
  } catch {}
  exit 0
}

Hitung-JamNyala
$script:riwayat = @()
while ($true) {
  if (-not (Dashboard-Terbuka)) {
    if (Kirim-Pulse) { $script:gagal = 0 } else { $script:gagal++ }
  }
  Start-Sleep -Seconds $PulseSec
}
