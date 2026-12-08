# agent_monitor.ps1 (v2) - agent pemantau PC lab SiPeKa Lab (poin 3 UAS)
#
# Baca-saja: tidak mengubah apa pun di PC. Kumpulkan telemetri LENGKAP:
#   live   - CPU per-inti, RAM rinci, disk fisik + volume, jaringan + Wi-Fi,
#            GPU + util, baterai, sensor suhu, proses teratas, uptime
#   statik - hardware (CPU/board/BIOS/OS/RAM per-slot), layar + EDID,
#            aplikasi terpasang, versi agent
# Data statik dikirim tiap 30 pulse (~5 menit), data live tiap pulse.
#
# Terenkripsi AES-256-CBC + HMAC-SHA256 (kunci dari token via PBKDF2) sehingga
# aman melintasi jaringan. Dijalankan Task Scheduler (logon + boot trigger,
# jendela tersembunyi) jadi tidak ada terminal yang terbuka.
param(
  [string]$Server = '__SERVER__',
  [string]$Token  = '__TOKEN__',
  [int]$PulseSec  = 20,
  [switch]$Sekali
)
$ErrorActionPreference = 'SilentlyContinue'
[System.Threading.Thread]::CurrentThread.CurrentCulture = [System.Globalization.CultureInfo]::InvariantCulture

$AgentVersion = '2.0'
$IdDir = Join-Path $env:LOCALAPPDATA 'SiPeKa'
$IdFile = Join-Path $IdDir 'machine.id'

# ---------- single instance: cegah dua agent berjalan bersamaan ----------
if (-not $Sekali) {
  try {
    $script:mutex = New-Object System.Threading.Mutex($false, 'SiPeKaAgentMonitorMutex')
    if (-not $script:mutex.WaitOne(0)) { exit 0 }
  } catch {}
}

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
  $pt = [Text.Encoding]::UTF8.GetBytes(($obj | ConvertTo-Json -Depth 10 -Compress))
  $aes = [System.Security.Cryptography.Aes]::Create()
  $aes.Key = $k.aes; $aes.IV = $iv; $aes.Mode = 'CBC'; $aes.Padding = 'PKCS7'
  $ct = $aes.CreateEncryptor().TransformFinalBlock($pt, 0, $pt.Length)
  $mac = New-Object System.Security.Cryptography.HMACSHA256(, $k.mac)
  $tag = $mac.ComputeHash($iv + $ct)
  $paket = @{ iv = @($iv); ct = @($ct); tag = @($tag); mode = 'cbc+hmac' }
  return [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes(($paket | ConvertTo-Json -Depth 3 -Compress)))
}

# ---------- helper ----------
function N($v, [int]$d = 2) {
  if ($null -eq $v) { return $null }
  try { $x = [double]$v } catch { return $null }
  if ([double]::IsNaN($x) -or [double]::IsInfinity($x)) { return $null }
  return [math]::Round($x, $d)
}
function KeGB($v) { if ($null -eq $v) { return $null }; return [math]::Round([double]$v / 1GB, 1) }
function KeMB($v) { if ($null -eq $v) { return $null }; return [math]::Round([double]$v / 1MB, 1) }

# ---------- tanda dashboard admin sedang DILIHAT di PC ini ----------
# Bila jendela dashboard SiPeKa sedang FOKUS, agent MELAMBATKAN pengiriman
# (bukan berhenti) supaya PC ini tetap ONLINE di dashboard saat admin melihat,
# sekaligus tetap ringan. Tab di latar belakang tidak memengaruhi apa pun.
function Dashboard-Terbuka {
  try {
    if (-not ('SiPeKaW32' -as [type])) {
      Add-Type -Namespace SiPeKaNative -Name SiPeKaW32 -MemberDefinition @'
[DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
[DllImport("user32.dll")] public static extern int GetWindowThreadProcessId(IntPtr hWnd, out int pid);
'@
    }
    $fg = [SiPeKaNative.SiPeKaW32]::GetForegroundWindow()
    if ($fg -eq [IntPtr]::Zero) { return $false }
    $fgPid = 0
    [void][SiPeKaNative.SiPeKaW32]::GetWindowThreadProcessId($fg, [ref]$fgPid)
    if (-not $fgPid) { return $false }
    $p = Get-Process -Id $fgPid -ErrorAction SilentlyContinue
    if ($p -and $p.MainWindowTitle -match 'SiPeKa') { return $true }
  } catch {}
  return $false
}

# ============================ DATA STATIK (tiap 30 pulse) ============================
function Get-Statik {
  $cs = Get-CimInstance Win32_ComputerSystem
  $bb = Get-CimInstance Win32_BaseBoard
  $bios = Get-CimInstance Win32_BIOS
  $os = Get-CimInstance Win32_OperatingSystem
  $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1

  $modul = @()
  foreach ($m in @(Get-CimInstance Win32_PhysicalMemory)) {
    $tipe = switch ([int]$m.SMBIOSMemoryType) {
      24 { 'DDR3' } 26 { 'DDR4' } 34 { 'DDR5' } 30 { 'LPDDR4' } 35 { 'LPDDR5' }
      default { "tipe $($m.SMBIOSMemoryType)" }
    }
    $bentuk = switch ([int]$m.FormFactor) { 8 { 'DIMM' } 12 { 'SODIMM' } default { "$($m.FormFactor)" } }
    $modul += [ordered]@{
      slot = ("$($m.DeviceLocator)").Trim(); bank = ("$($m.BankLabel)").Trim()
      gb = (KeGB $m.Capacity); speed = $m.Speed; speed_terpasang = $m.ConfiguredClockSpeed
      vendor = ("$($m.Manufacturer)").Trim(); part = ("$($m.PartNumber)").Trim()
      serial = ("$($m.SerialNumber)").Trim(); tipe = $tipe; bentuk = $bentuk
      volt_mv = $m.ConfiguredVoltage; ecc = ([int]$m.TotalWidth -gt [int]$m.DataWidth)
    }
  }

  # layar + nama monitor dari EDID
  $layar = @()
  try {
    Add-Type -AssemblyName System.Windows.Forms -ErrorAction SilentlyContinue
    $namaEdid = $null
    try {
      foreach ($d in @(Get-ChildItem 'HKLM:\SYSTEM\CurrentControlSet\Enum\DISPLAY' -ErrorAction SilentlyContinue)) {
        foreach ($i in @(Get-ChildItem $d.PSPath -ErrorAction SilentlyContinue)) {
          $e = (Get-ItemProperty (Join-Path $i.PSPath 'Device Parameters') -Name EDID -ErrorAction SilentlyContinue).EDID
          if (-not $e -or $e.Length -lt 128) { continue }
          foreach ($o in 54, 72, 90, 108) {
            if ($e[$o] -eq 0 -and $e[$o + 1] -eq 0 -and $e[$o + 3] -eq 0xFC) {
              $t = ([Text.Encoding]::ASCII.GetString($e, $o + 5, 13) -replace "[^\x20-\x7E]", '').Trim()
              if ($t) { $namaEdid = $t; break }
            }
          }
          if ($namaEdid) { break }
        }
        if ($namaEdid) { break }
      }
    } catch {}
    foreach ($s in [System.Windows.Forms.Screen]::AllScreens) {
      $layar += [ordered]@{
        device = $s.DeviceName; utama = $s.Primary
        w = $s.Bounds.Width; h = $s.Bounds.Height; bits = $s.BitsPerPixel
        nama = $namaEdid
      }
    }
  } catch {}

  # aplikasi terpasang (inventaris)
  $aplikasi = @()
  foreach ($k in @(
      'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
      'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
      'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*')) {
    foreach ($a in @(Get-ItemProperty $k -ErrorAction SilentlyContinue)) {
      if (-not $a.DisplayName) { continue }
      $aplikasi += [ordered]@{
        nama = ("$($a.DisplayName)").Trim(); versi = ("$($a.DisplayVersion)").Trim()
        vendor = ("$($a.Publisher)").Trim(); tanggal = ("$($a.InstallDate)").Trim()
      }
    }
  }
  $aplikasi = @($aplikasi | Sort-Object { $_.nama } -Unique)

  return [ordered]@{
    sistem = [ordered]@{
      host = $env:COMPUTERNAME; user = $env:USERNAME
      vendor = ("$($cs.Manufacturer)").Trim(); model = ("$($cs.Model)").Trim()
      board = ("$($bb.Manufacturer) $($bb.Product)").Trim()
      bios = ("$($bios.SMBIOSBIOSVersion)").Trim(); bios_vendor = ("$($bios.Manufacturer)").Trim()
      bios_tanggal = $(if ($bios.ReleaseDate) { $bios.ReleaseDate.ToString('yyyy-MM-dd') } else { $null })
      os = ("$($os.Caption)").Trim(); versi_os = "$($os.Version)"; build = "$($os.BuildNumber)"
      arsitektur = "$($os.OSArchitecture)"
      instalasi_os = $(if ($os.InstallDate) { $os.InstallDate.ToString('yyyy-MM-dd') } else { $null })
      boot = $(if ($os.LastBootUpTime) { ([DateTimeOffset]$os.LastBootUpTime).ToUnixTimeSeconds() } else { $null })
      ram_total_gb = (KeGB $cs.TotalPhysicalMemory)
    }
    cpu_statik = [ordered]@{
      nama = ("$($cpu.Name)").Trim(); vendor = ("$($cpu.Manufacturer)").Trim()
      inti = $cpu.NumberOfCores; utas = $cpu.NumberOfLogicalProcessors
      base_mhz = $cpu.CurrentClockSpeed; max_mhz = $cpu.MaxClockSpeed
      socket = ("$($cpu.SocketDesignation)").Trim(); processor_id = ("$($cpu.ProcessorId)").Trim()
      l2_kb = $cpu.L2CacheSize; l3_kb = $cpu.L3CacheSize; deskripsi = "$($cpu.Description)"
    }
    ram_modul = $modul
    layar = $layar
    aplikasi = $aplikasi
    versi_agent = $AgentVersion
  }
}

# ============================ DATA LIVE (tiap pulse) ============================
function Get-Live {
  $os = Get-CimInstance Win32_OperatingSystem
  $cs = Get-CimInstance Win32_ComputerSystem
  $cpuStat = Get-CimInstance Win32_Processor | Select-Object -First 1

  # ----- CPU per inti -----
  $tiap = @()
  $bebanTotal = $null; $dpc = $null; $interrupt = $null; $c1 = $null; $c2 = $null; $c3 = $null; $perf = $null
  try {
    foreach ($r in @(Get-CimInstance Win32_PerfFormattedData_Counters_ProcessorInformation -ErrorAction Stop)) {
      if ($r.Name -eq '_Total') {
        $bebanTotal = (N $r.PercentProcessorUtility 1)
        if ($null -eq $bebanTotal) { $bebanTotal = (N $r.PercentProcessorTime 1) }
        $dpc = (N $r.PercentDPCTime 1); $interrupt = (N $r.PercentInterruptTime 1)
        $c1 = (N $r.PercentC1Time 1); $c2 = (N $r.PercentC2Time 1); $c3 = (N $r.PercentC3Time 1)
        $perf = (N $r.PercentProcessorPerformance 1)
        continue
      }
      if ($r.Name -notmatch '^(\d+),(\d+)$') { continue }
      $util = (N $r.PercentProcessorUtility 1)
      if ($null -eq $util) { $util = (N $r.PercentProcessorTime 1) }
      $mhz = $null
      if ($r.ProcessorFrequency -and $r.PercentProcessorPerformance) {
        $mhz = [math]::Round([double]$r.ProcessorFrequency * [double]$r.PercentProcessorPerformance / 100.0)
      }
      $tiap += [ordered]@{
        i = [int]$Matches[2]; util = $util; mhz = $mhz
        c1 = (N $r.PercentC1Time 1); c2 = (N $r.PercentC2Time 1); c3 = (N $r.PercentC3Time 1)
      }
    }
    $tiap = @($tiap | Sort-Object { $_.i })
  } catch {}
  if ($null -eq $bebanTotal) { $bebanTotal = (N $cpuStat.LoadPercentage 1) }

  $daftar = @(Get-Process -ErrorAction SilentlyContinue)
  $utasTotal = 0; $handleTotal = 0
  foreach ($p in $daftar) {
    try { $utasTotal += $p.Threads.Count } catch {}
    try { $handleTotal += $p.HandleCount } catch {}
  }

  # ----- daya CPU (RAPL) + suhu -----
  $dayaCpu = $null; $dayaRinci = [ordered]@{}
  try {
    foreach ($e in @(Get-CimInstance Win32_PerfFormattedData_Counters_EnergyMeter -ErrorAction Stop)) {
      if (-not $e.Name) { continue }
      $w = [math]::Round([double]$e.Power / 1000000.0, 2)
      $dayaRinci[$e.Name] = $w
      if ($e.Name -match 'pkg') { $dayaCpu = $w }
    }
  } catch {}
  $suhuCpu = $null; $suhuRinci = @()
  try {
    foreach ($t in @(Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature -ErrorAction Stop)) {
      $c = [math]::Round(($t.CurrentTemperature / 10.0) - 273.15, 1)
      $suhuRinci += [ordered]@{ zona = ("$($t.InstanceName)").Trim(); c = $c }
      if ($null -eq $suhuCpu -or $c -gt $suhuCpu) { $suhuCpu = $c }
    }
  } catch {}

  # ----- RAM -----
  $ram = [ordered]@{
    total_gb = (KeGB $cs.TotalPhysicalMemory)
    bebas_gb = (KeGB ([double]$os.FreePhysicalMemory * 1KB))
    tersedia_gb = $null; committed_gb = $null; commit_limit_gb = $null; cache_gb = $null
    pool_paged_mb = $null; pool_nonpaged_mb = $null; pages_detik = $null; page_fault_detik = $null
  }
  try {
    $mm = Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory -ErrorAction Stop | Select-Object -First 1
    $ram.tersedia_gb = (KeGB $mm.AvailableBytes)
    $ram.committed_gb = (KeGB $mm.CommittedBytes)
    $ram.commit_limit_gb = (KeGB $mm.CommitLimit)
    $ram.cache_gb = (KeGB $mm.CacheBytes)
    $ram.pool_paged_mb = (KeMB $mm.PoolPagedBytes)
    $ram.pool_nonpaged_mb = (KeMB $mm.PoolNonpagedBytes)
    $ram.pages_detik = $mm.PagesPerSec
    $ram.page_fault_detik = $mm.PageFaultsPerSec
  } catch {}
  if ($null -eq $ram.tersedia_gb) { $ram.tersedia_gb = $ram.bebas_gb }
  $ram['dipakai_gb'] = if ($ram.total_gb -and $null -ne $ram.tersedia_gb) { [math]::Round($ram.total_gb - $ram.tersedia_gb, 1) } else { $null }
  $ram['persen'] = if ($ram.total_gb -and $null -ne $ram.tersedia_gb) { [math]::Round(($ram.total_gb - $ram.tersedia_gb) / $ram.total_gb * 100, 1) } else { $null }

  # ----- disk -----
  $disk = [ordered]@{}
  $volume = @()
  foreach ($d in @(Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3')) {
    $huruf = "$($d.DeviceID)".Trim(':')
    $disk[$huruf] = [ordered]@{ total_gb = (KeGB $d.Size); bebas_gb = (KeGB $d.FreeSpace) }
    $volume += [ordered]@{
      nama = "$($d.DeviceID)"; label = ("$($d.VolumeName)").Trim(); fs = "$($d.FileSystem)"
      total_gb = (KeGB $d.Size); bebas_gb = (KeGB $d.FreeSpace)
    }
  }
  $fisik = @()
  try {
    foreach ($p in @(Get-CimInstance Win32_PerfFormattedData_PerfDisk_PhysicalDisk -ErrorAction Stop)) {
      if ($p.Name -eq '_Total') { continue }
      $fisik += [ordered]@{
        nama = $p.Name
        baca_bps = [double]$p.DiskReadBytesPerSec; tulis_bps = [double]$p.DiskWriteBytesPerSec
        sibuk = (N $p.PercentDiskTime 1)
        lat_baca_ms = (N ([double]$p.AvgDisksecPerRead * 1000) 2)
        lat_tulis_ms = (N ([double]$p.AvgDisksecPerWrite * 1000) 2)
        antre = (N $p.CurrentDiskQueueLength 1)
        iops_baca = (N $p.DiskReadsPerSec 0); iops_tulis = (N $p.DiskWritesPerSec 0)
      }
    }
  } catch {}
  $disk['volume'] = $volume
  $disk['fisik'] = $fisik

  # ----- jaringan + Wi-Fi -----
  $nets = [ordered]@{}
  $adapter = @()
  try {
    foreach ($a in @(Get-NetAdapter -Physical -ErrorAction SilentlyContinue)) {
      $stats = $null
      try { $stats = Get-NetAdapterStatistics -Name $a.Name -ErrorAction Stop } catch {}
      $nets["$($a.Name)"] = [ordered]@{
        status = "$($a.Status)"
        kecepatan_mbps = $(if ($a.LinkSpeed) { "$($a.LinkSpeed)" } else { $null })
        rx_mb = $(if ($stats) { [math]::Round($stats.ReceivedBytes / 1MB, 1) } else { $null })
        tx_mb = $(if ($stats) { [math]::Round($stats.SentBytes / 1MB, 1) } else { $null })
        rx_detik_mb = $(if ($stats) { [math]::Round($stats.ReceivedBytesPerSec / 1MB, 2) } else { $null })
        tx_detik_mb = $(if ($stats) { [math]::Round($stats.SentBytesPerSec / 1MB, 2) } else { $null })
      }
    }
  } catch {}
  # cadangan: adapter non-"Physical" (Wi-Fi virtual, VPN) tetap dicatat bila aktif
  if ($nets.Count -eq 0) {
    try {
      foreach ($a in @(Get-NetAdapter -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq 'Up' })) {
        $stats = $null
        try { $stats = Get-NetAdapterStatistics -Name $a.Name -ErrorAction Stop } catch {}
        $nets["$($a.Name)"] = [ordered]@{
          status = "$($a.Status)"
          kecepatan_mbps = $(if ($a.LinkSpeed) { "$($a.LinkSpeed)" } else { $null })
          rx_mb = $(if ($stats) { [math]::Round($stats.ReceivedBytes / 1MB, 1) } else { $null })
          tx_mb = $(if ($stats) { [math]::Round($stats.SentBytes / 1MB, 1) } else { $null })
          rx_detik_mb = $(if ($stats) { [math]::Round($stats.ReceivedBytesPerSec / 1MB, 2) } else { $null })
          tx_detik_mb = $(if ($stats) { [math]::Round($stats.SentBytesPerSec / 1MB, 2) } else { $null })
        }
      }
    } catch {}
  }
  try {
    foreach ($n in @(Get-CimInstance Win32_PerfFormattedData_Tcpip_NetworkInterface -ErrorAction Stop)) {
      if ($n.Name -match 'isatap|Loopback|Teredo|Pseudo|WFP') { continue }
      if ([double]$n.BytesReceivedPerSec -le 0 -and [double]$n.BytesSentPerSec -le 0) { continue }
      $adapter += [ordered]@{
        nama = $n.Name
        rx_bps = [double]$n.BytesReceivedPerSec; tx_bps = [double]$n.BytesSentPerSec
        pkt_rx = [double]$n.PacketsReceivedPerSec; pkt_tx = [double]$n.PacketsSentPerSec
        err_in = [double]$n.PacketsReceivedErrors; err_out = [double]$n.PacketsOutboundErrors
        drop = [double]$n.PacketsReceivedDiscarded
        bandwidth_bps = [double]$n.CurrentBandwidth
      }
    }
  } catch {}
  $wifi = $null
  try {
    $w = [ordered]@{}
    foreach ($ln in (netsh wlan show interfaces 2>$null)) {
      if ($ln -match '^\s*([^:]+?)\s*:\s*(.*)$') {
        $k = $Matches[1].Trim(); if (-not $w.Contains($k)) { $w[$k] = $Matches[2].Trim() }
      }
    }
    if ($w.Count -gt 0) {
      $kanal = $w['Channel']; $band = $w['Band']; $freq = $null
      if ("$kanal" -match '^\d+$') {
        $ch = [int]$kanal
        if ($band -like '2.4*') { $freq = if ($ch -eq 14) { 2484 } else { 2407 + 5 * $ch } }
        elseif ($band -like '5*') { $freq = 5000 + 5 * $ch }
        elseif ($band -like '6*') { $freq = 5950 + 5 * $ch }
      }
      $wifi = [ordered]@{
        ssid = $w['SSID']; bssid = $w['AP BSSID']; state = $w['State']; band = $band
        channel = $kanal; freq_mhz = $freq; radio = $w['Radio type']; auth = $w['Authentication']
        cipher = $w['Cipher']; signal = $w['Signal']; rx_mbps = $w['Receive rate (Mbps)']
        tx_mbps = $w['Transmit rate (Mbps)']; adapter = $w['Description']; profile = $w['Profile']
      }
    }
  } catch {}

  # ----- GPU -----
  $gpu = @()
  $utilGpu = @{}
  try {
    foreach ($g in @(Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine -ErrorAction Stop)) {
      if (-not $g.Name) { continue }
      if ($g.Name -match '^pid_(\d+)_.*_eng_(\d+)_engtype_(.+)$') {
        $v = [double]$g.UtilizationPercentage
        if ($v -le 0) { continue }
        $pidG = [int]$Matches[1]; $et = $Matches[3]
        if (-not $utilGpu[$pidG]) { $utilGpu[$pidG] = @{} }
        $utilGpu[$pidG][$et] = [double]$utilGpu[$pidG][$et] + $v
      }
    }
  } catch {}
  foreach ($v in @(Get-CimInstance Win32_VideoController)) {
    $util = $null
    try {
      $tot = 0.0
      foreach ($pk in $utilGpu.Keys) {
        foreach ($et in $utilGpu[$pk].Keys) { $x = [double]$utilGpu[$pk][$et]; if ($x -gt $tot) { $tot = $x } }
      }
      if ($tot -gt 0) { $util = (N ([math]::Min(100.0, $tot)) 1) }
    } catch {}
    $gpu += [ordered]@{
      nama = ("$($v.Name)").Trim(); driver = "$($v.DriverVersion)"
      driver_tanggal = $(if ($v.DriverDate) { $v.DriverDate.ToString('yyyy-MM-dd') } else { $null })
      vram_gb = (KeGB $v.AdapterRAM); w = $v.CurrentHorizontalResolution; h = $v.CurrentVerticalResolution
      hz = $v.CurrentRefreshRate; max_hz = $v.MaxRefreshRate; status = "$($v.Status)"
      util = $util
    }
  }

  # ----- baterai -----
  $baterai = $null
  try {
    $b = Get-CimInstance Win32_Battery -ErrorAction Stop | Select-Object -First 1
    if ($b) {
      $baterai = [ordered]@{
        persen = $b.EstimatedChargeRemaining
        status = $(switch ([int]$b.BatteryStatus) {
            1 { 'mengosongkan' } 2 { 'AC' } 6 { 'mengisi' } 7 { 'mengisi' } 8 { 'mengisi' } 9 { 'mengisi' }
            default { "kode $($b.BatteryStatus)" }
          })
        ac = ([int]$b.BatteryStatus -ge 2)
        tersisa_menit = $(if ([int]$b.EstimatedRunTime -lt 71582788) { $b.EstimatedRunTime } else { $null })
      }
      try {
        $w = Get-CimInstance -Namespace root/wmi -ClassName BatteryStatus -ErrorAction Stop | Select-Object -First 1
        if ($w) {
          $baterai['tegangan_mv'] = $w.Voltage
          $baterai['laju_isi_mw'] = $w.ChargeRate
          $baterai['laju_buang_mw'] = $w.DischargeRate
          $baterai['mengisi'] = [bool]$w.Charging
          $baterai['mengosongkan'] = [bool]$w.Discharging
        }
      } catch {}
    }
  } catch {}

  # ----- proses teratas -----
  $proses = @()
  try {
    $gabung = @{}
    foreach ($p in $daftar) {
      if (-not $p.Name) { continue }
      if (-not $gabung.ContainsKey($p.Name)) {
        $gabung[$p.Name] = [ordered]@{
          nama = $p.Name; mem_mb = 0L; jml = 0; ws = 0L; priv = 0L
          utas = 0; handle = 0; pid = $p.Id
        }
      }
      $e = $gabung[$p.Name]
      $e.jml++
      $e.mem_mb += [long]($p.WorkingSet64 / 1MB)
      $e.ws += [long]$p.WorkingSet64
      try { $e.priv += [long]$p.PrivateMemorySize64 } catch {}
      try { $e.utas += $p.Threads.Count } catch {}
      try { $e.handle += $p.HandleCount } catch {}
    }
    $proses = @($gabung.Values | Sort-Object { -$_.mem_mb } | Select-Object -First 12 | ForEach-Object {
        [ordered]@{
          nama = $_.nama; mem_mb = $_.mem_mb; jml = $_.jml
          ws_mb = (KeMB $_.ws); priv_mb = (KeMB $_.priv)
          utas = $_.utas; handle = $_.handle; pid = $_.pid
        }
      })
  } catch {}

  $uptimeJam = $null
  try { $uptimeJam = [math]::Round(((Get-Date) - $os.LastBootUpTime).TotalHours, 2) } catch {}

  return [ordered]@{
    machine_id = $script:machineId
    host = $env:COMPUTERNAME
    user = $env:USERNAME
    waktu_agent = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    cpu = [ordered]@{
      nama = ("$($cpuStat.Name)").Trim()
      beban = $bebanTotal
      inti = $(if ($cpuStat.NumberOfCores) { $cpuStat.NumberOfCores } else { $tiap.Count })
      utas = $(if ($cpuStat.NumberOfLogicalProcessors) { $cpuStat.NumberOfLogicalProcessors } else { $tiap.Count })
      tiap_inti = $tiap
      proses = $daftar.Count; utas_total = $utasTotal; handle = $handleTotal
      dpc = $dpc; interrupt = $interrupt; c1 = $c1; c2 = $c2; c3 = $c3; perf = $perf
      daya_w = $dayaCpu; daya_rinci = $dayaRinci; suhu_c = $suhuCpu
    }
    ram = $ram
    disk = $disk
    gpu = $gpu
    jaringan = $nets
    jaringan_adapter = $adapter
    wifi = $wifi
    baterai = $baterai
    suhu = $suhuRinci
    proses_top = $proses
    uptime_jam = "$uptimeJam"
    jam_nyala_minggu = $(if ($script:jamNyala) { "$($script:jamNyala)" } else { '' })
    versi_agent = $AgentVersion
    tugas = ''
  }
}

function Hitung-JamNyala {
  try {
    $ev = @(Get-WinEvent -FilterHashtable @{LogName = 'System'; StartTime = (Get-Date).AddDays(-28) } -MaxEvents 4000 -ErrorAction SilentlyContinue |
      ForEach-Object { $_.TimeCreated } | Sort-Object)
    if ($ev.Count -gt 1) {
      $hari = ($ev[-1] - $ev[0]).TotalDays; $menit = 0
      for ($i = 1; $i -lt $ev.Count; $i++) {
        $g = ($ev[$i] - $ev[$i - 1]).TotalMinutes
        if ($g -le 60) { $menit += $g }
      }
      if ($hari -ge 7) { $script:jamNyala = [math]::Round($menit / 60 / ($hari / 7)) }
    }
  } catch {}
}

# ============================ PENGIRIM ============================
$LogFile = Join-Path $env:LOCALAPPDATA 'SiPeKa\agent.log'
function Tulis-Log([string]$pesan) {
  try {
    $baris = (Get-Date).ToString('HH:mm:ss') + ' ' + $pesan
    Add-Content -LiteralPath $LogFile -Value $baris -Encoding UTF8 -ErrorAction Stop
    # jaga log tetap kecil (maks ~200 baris)
    $isi = @(Get-Content -LiteralPath $LogFile -ErrorAction SilentlyContinue)
    if ($isi.Count -gt 200) { $isi[-120..-1] | Set-Content -LiteralPath $LogFile -Encoding UTF8 }
  } catch {}
}

function Kirim-Pulse([bool]$denganStatik) {
  try {
    $d = Get-Live
    if ($denganStatik) { try { $d['statik'] = Get-Statik } catch {} }
    $b64 = Protect-Json $d $Token
    $body = @{ token = $Token; paket = $b64 } | ConvertTo-Json -Compress
    [void](Invoke-RestMethod -Uri "$Server/api/monitor/pulse" -Method Post -Body $body `
        -ContentType 'application/json' -TimeoutSec 20 `
        -UserAgent 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) SiPeKaAgent/2.0')
    Tulis-Log ("OK kirim (" + [math]::Round($b64.Length / 1024) + " KB b64, statik=" + $denganStatik + ")")
    return $true
  } catch {
    Tulis-Log ("GAGAL: " + $_.Exception.Message)
    return $false
  }
}

if ($env:SIPEKA_PURGE -eq '1') {
  $body = @{ token = $Token; machine_id = $script:machineId } | ConvertTo-Json -Compress
  try {
    [void](Invoke-RestMethod -Uri "$Server/api/monitor/purge" -Method Post -Body $body `
        -ContentType 'application/json' -TimeoutSec 15 `
        -UserAgent 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) SiPeKaAgent/2.0')
  } catch {}
  exit 0
}

if ($Sekali) {
  $l = Get-Live
  try { $l['statik'] = Get-Statik } catch {}
  $j = $l | ConvertTo-Json -Depth 10 -Compress
  Write-Output ("PANJANG_JSON=" + $j.Length)
  Write-Output $j
  exit 0
}

Tulis-Log ("AGENT MULAI v" + $AgentVersion + " | server=" + $Server + " | pulse=" + $PulseSec)
Hitung-JamNyala
$n = 0
while ($true) {
  # dashboard sedang dilihat admin -> kirim tetap jalan, tapi 3x lebih lambat
  # (maksimum 30 detik, tetap di bawah batas offline 45 detik)
  $jeda = $PulseSec
  if (Dashboard-Terbuka) { $jeda = [math]::Min(30, [math]::Max($PulseSec, $PulseSec * 3)) }

  $denganStatik = (($n % 30) -eq 0)
  if (Kirim-Pulse $denganStatik) { $script:gagal = 0 } else { $script:gagal++ }
  $n++
  Start-Sleep -Seconds $jeda
}
