<# :
@echo off
set "SELF=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "iex ((Get-Content $env:SELF) -join [Environment]::NewLine)"
set "HASIL=%errorlevel%"
timeout /t 15 >nul 2>&1 || pause
if not "%HASIL%"=="10" exit /b
(goto) 2>nul & del "%~f0"
#>
# SiPeKa Lab: baca info perangkat lalu kirim ke server tim. Tidak mengubah komputer,
# tidak membaca isi berkas atau nama pengguna, tidak memasang apa pun. Yang dibaca: spesifikasi,
# kesehatan, beban 20 detik, dan daftar aplikasi yang sering dipakai (nama program saja). Pakai dengan izin laboran.
# Versi hapus-otomatis menghapus dirinya (di folder mana pun) setelah data terkirim atau
# tersimpan di cadangan_scan.csv. Versi TETAP tidak pernah menghapus dirinya.
$server = '__SERVER__'
$token  = '__TOKEN__'
$hapus  = '__HAPUS__'
$ErrorActionPreference = 'SilentlyContinue'
function wmi($c) { Get-WmiObject -Class $c }

# Nama lab diambil dari nama berkas: SCAN_LabJaringan.bat -> LabJaringan
$lab = [IO.Path]::GetFileNameWithoutExtension($env:SELF) -replace '^SCAN[_ -]*(TETAP[_ -]*)?', ''
$cs = wmi Win32_ComputerSystem; $bios = wmi Win32_BIOS; $os = wmi Win32_OperatingSystem
$cpu = @(wmi Win32_Processor)[0]
$c = Get-WmiObject Win32_LogicalDisk -Filter "DeviceID='C:'"
$disk = @()
try { $disk = @(Get-PhysicalDisk -ErrorAction Stop | Where-Object { $_.BusType -ne 'USB' } | ForEach-Object { '{0} {1}GB {2}' -f $_.MediaType, [math]::Round($_.Size/1GB), $_.HealthStatus }) } catch {}
if (-not $disk) { $disk = @(wmi Win32_DiskDrive | Where-Object { $_.InterfaceType -ne 'USB' } | ForEach-Object { '{0}GB {1}' -f [math]::Round($_.Size/1GB), $_.Status }) }
$bad = @(wmi Win32_PnPEntity | Where-Object { $_.ConfigManagerErrorCode -ne 0 } | ForEach-Object { $_.Name })
$net = @(wmi Win32_NetworkAdapterConfiguration | Where-Object { $_.IPEnabled })
$boot = $os.ConvertToDateTime($os.LastBootUpTime)
$crash = @(Get-WinEvent -FilterHashtable @{LogName='System'; Id=41,6008; StartTime=(Get-Date).AddDays(-30)} -MaxEvents 100).Count

# Perkiraan jam menyala per minggu: jumlahkan jarak antar catatan sistem yang <= 60 menit.
$jam = ''
$ev = @(Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=(Get-Date).AddDays(-28)} -MaxEvents 6000 | ForEach-Object { $_.TimeCreated } | Sort-Object)
if ($ev.Count -gt 1) {
  $hari = ($ev[-1] - $ev[0]).TotalDays; $menit = 0
  for ($i = 1; $i -lt $ev.Count; $i++) { $g = ($ev[$i] - $ev[$i-1]).TotalMinutes; if ($g -le 60) { $menit += $g } }
  if ($hari -ge 7) { $jam = [math]::Round($menit / 60 / ($hari / 7)) }
}

# ---- Kesehatan lanjutan. Sebagian hanya terbaca bila dijalankan sebagai Administrator. ----
$admin = $false
try { $admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole('Administrator') } catch {}
$kode = @"
using System; using System.Runtime.InteropServices;
public static class Nvme {
  [DllImport("kernel32.dll", CharSet=CharSet.Unicode)] static extern IntPtr CreateFile(string f, uint a, uint s, IntPtr p, uint d, uint fl, IntPtr t);
  [DllImport("kernel32.dll")] static extern bool DeviceIoControl(IntPtr h, uint c, IntPtr i, uint il, IntPtr o, uint ol, out uint r, IntPtr ov);
  [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
  public static byte[] Smart(int disk) {
    IntPtr h = CreateFile(@"\\.\PhysicalDrive" + disk, 0, 3, IntPtr.Zero, 3, 0, IntPtr.Zero);
    if (h == (IntPtr)(-1)) return null;
    int total = 560; IntPtr b = Marshal.AllocHGlobal(total);
    try {
      for (int i = 0; i < total; i++) Marshal.WriteByte(b, i, 0);
      Marshal.WriteInt32(b, 0, 50); Marshal.WriteInt32(b, 8, 3); Marshal.WriteInt32(b, 12, 2);
      Marshal.WriteInt32(b, 16, 2); Marshal.WriteInt32(b, 24, 40); Marshal.WriteInt32(b, 28, 512);
      uint r; if (!DeviceIoControl(h, 0x2D1400, b, (uint)total, b, (uint)total, out r, IntPtr.Zero)) return null;
      byte[] res = new byte[512]; Marshal.Copy(new IntPtr(b.ToInt64() + 48), res, 0, 512); return res;
    } finally { Marshal.FreeHGlobal(b); CloseHandle(h); }
  }
}
"@
try { Add-Type -TypeDefinition $kode -ErrorAction Stop } catch {}

$smart = @(); $sehat = @(); $jamDisk = @(); $suhu = @(); $tulis = @(); $errMedia = $null
$fisik = @(); try { $fisik = @(Get-PhysicalDisk -ErrorAction Stop | Where-Object { $_.BusType -ne 'USB' }) } catch {}
foreach ($p in $fisik) {
  $info = "$($p.FriendlyName) [$($p.BusType)]"
  $n = $null; try { if ("$($p.BusType)" -eq 'NVMe') { $n = [Nvme]::Smart([int]$p.DeviceId) } } catch {}
  if ($n) {
    $s = 100 - [math]::Min([int]$n[5], 100); $t = [BitConverter]::ToUInt16($n, 1) - 273
    $j = [BitConverter]::ToUInt64($n, 128); $w = [math]::Round([BitConverter]::ToUInt64($n, 48) * 512000 / 1e12, 1)
    $e = [BitConverter]::ToUInt64($n, 160)
    $sehat += $s; $suhu += $t; $jamDisk += $j; $tulis += $w; $errMedia = [double]$errMedia + $e
    $info += " sehat $s%, spare $($n[3])%, $t C, $j jam, tulis $w TB, error media $e, mati paksa $([BitConverter]::ToUInt64($n, 144)), peringatan $($n[0])"
  } else {
    $rc = $null; try { $rc = $p | Get-StorageReliabilityCounter -ErrorAction Stop } catch {}
    if ($rc) {
      if ($null -ne $rc.Wear -and "$($p.MediaType)" -eq 'SSD') { $sehat += 100 - $rc.Wear; $info += " sehat $(100 - $rc.Wear)%" }
      if ($rc.Temperature) { $suhu += $rc.Temperature; $info += " $($rc.Temperature) C" }
      if ($rc.PowerOnHours) { $jamDisk += $rc.PowerOnHours; $info += " $($rc.PowerOnHours) jam" }
      if ($null -ne $rc.ReadErrorsTotal) { $errMedia = [double]$errMedia + $rc.ReadErrorsTotal + $rc.WriteErrorsTotal }
    }
  }
  $smart += $info
}
$ramalGagal = @(Get-WmiObject -Namespace root\wmi -Class MSStorageDriver_FailurePredictStatus | Where-Object { $_.PredictFailure }).Count
if ($ramalGagal) { $smart += "SMART meramalkan $ramalGagal disk akan gagal" }
function minimal($a) { if ($a.Count) { ($a | Measure-Object -Minimum).Minimum } }
function maksimal($a) { if ($a.Count) { ($a | Measure-Object -Maximum).Maximum } }

$bat = ''; $siklus = ''
if (@(wmi Win32_Battery).Count) {
  $xmlBat = Join-Path $env:TEMP 'sipeka_baterai.xml'
  powercfg /batteryreport /xml /output $xmlBat 2>&1 | Out-Null
  if (Test-Path $xmlBat) {
    try {
      [xml]$x = (Get-Content $xmlBat) -join "`n"
      $b = @($x.BatteryReport.Batteries.Battery)[0]
      if ([double]$b.DesignCapacity -gt 0) { $bat = [math]::Round(100 * [double]$b.FullChargeCapacity / [double]$b.DesignCapacity) }
      $siklus = $b.CycleCount
    } catch {}
    Remove-Item $xmlBat -Force
  }
}

$sejak = (Get-Date).AddDays(-30)
function hitung($f) { @(Get-WinEvent -FilterHashtable $f -MaxEvents 200).Count }
$bsod = hitung @{LogName='System'; ProviderName='Microsoft-Windows-WER-SystemErrorReporting'; Id=1001; StartTime=$sejak}
$whea = hitung @{LogName='System'; ProviderName='Microsoft-Windows-WHEA-Logger'; Level=1,2,3; StartTime=$sejak}
$appCrash = hitung @{LogName='Application'; ProviderName='Application Error'; Id=1000; StartTime=$sejak}
$errDisk = hitung @{LogName='System'; ProviderName='disk'; Id=7,51,52,153; StartTime=$sejak}
$modul = @(wmi Win32_PhysicalMemory | ForEach-Object { '{0}GB {1}MHz' -f [math]::Round($_.Capacity/1GB), $_.Speed })
$gpu = @(wmi Win32_VideoController | ForEach-Object { $_.Name })
$volume = @(Get-WmiObject Win32_LogicalDisk -Filter 'DriveType=3' | ForEach-Object { '{0} sisa {1}/{2}GB' -f $_.DeviceID, [math]::Round($_.FreeSpace/1GB), [math]::Round($_.Size/1GB) })

# ---- Beban saat dipindai: sampel 20 detik (CPU, RAM, disk, GPU) dan aplikasi yang paling berat ----
$sCpu = @(); $sRam = @(); $sDisk = @(); $sGpu = @(); $procCpu = @{}; $procRam = @{}
$inti = [math]::Max(1, [int]$cs.NumberOfLogicalProcessors)
Write-Host 'Mengukur beban selama 20 detik...'
for ($i = 0; $i -lt 10; $i++) {
  $sCpu += (Get-WmiObject Win32_PerfFormattedData_PerfOS_Processor -Filter "Name='_Total'").PercentProcessorTime
  $o = Get-WmiObject Win32_OperatingSystem
  $sRam += [math]::Round(100 * ($o.TotalVisibleMemorySize - $o.FreePhysicalMemory) / $o.TotalVisibleMemorySize)
  $sDisk += (Get-WmiObject Win32_PerfFormattedData_PerfDisk_PhysicalDisk -Filter "Name='_Total'").PercentDiskTime
  $g = @(Get-WmiObject Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine | Where-Object { $_.Name -like '*engtype_3D*' } | Measure-Object -Property UtilizationPercentage -Sum).Sum
  if ($null -ne $g) { $sGpu += [math]::Min($g, 100) }
  foreach ($pr in @(Get-WmiObject Win32_PerfFormattedData_PerfProc_Process | Where-Object { $_.Name -notin '_Total', 'Idle' })) {
    $nm = $pr.Name -replace '#\d+$', ''
    $procCpu[$nm] = [double]$procCpu[$nm] + $pr.PercentProcessorTime / $inti
    $procRam[$nm] = [double]$procRam[$nm] + $pr.WorkingSetPrivate / 1MB
  }
  Start-Sleep -Seconds 2
}
function rata($a) { if ($a.Count) { [math]::Round(($a | Measure-Object -Average).Average, 1) } }
$topCpu = @($procCpu.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 5 | ForEach-Object { '{0} {1}%' -f $_.Name, [math]::Round($_.Value / 10, 1) })
$topRam = @($procRam.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 5 | ForEach-Object { '{0} {1}MB' -f $_.Name, [math]::Round($_.Value / 10) })

# ---- Aplikasi yang sering dipakai (riwayat UserAssist profil yang menjalankan skrip ini) ----
function rot13($t) { -join ($t.ToCharArray() | ForEach-Object { $c = [int]$_
  if ($c -ge 65 -and $c -le 90) { [char](($c - 65 + 13) % 26 + 65) } elseif ($c -ge 97 -and $c -le 122) { [char](($c - 97 + 13) % 26 + 97) } else { $_ } }) }
$apl = @{}
foreach ($g in @(Get-ChildItem 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\UserAssist')) {
  $k = Get-Item (Join-Path $g.PSPath 'Count')
  foreach ($n in $k.GetValueNames()) {
    $b = $k.GetValue($n)
    if ($b -is [byte[]] -and $b.Length -ge 68) {
      $nama = (rot13 $n) -replace '^.*[\\!]', ''
      if ($nama -notmatch '^UEME_' -and ($nama -match '\.(exe|lnk)$' -or $nama -match '^[\w.]+_\w+$')) {
        $e = $apl[$nama]; if (-not $e) { $e = @{ n = 0; ms = 0 }; $apl[$nama] = $e }
        $e.n += [BitConverter]::ToUInt32($b, 4); $e.ms += [BitConverter]::ToUInt32($b, 12)
      }
    }
  }
}
$aplSering = @($apl.GetEnumerator() | Where-Object { $_.Value.ms -gt 0 } | Sort-Object { $_.Value.ms } -Descending | Select-Object -First 8 |
  ForEach-Object { '{0} {1} jam, {2}x' -f $_.Name, [math]::Round($_.Value.ms / 3600000, 1), $_.Value.n })
$boot30 = hitung @{LogName='System'; ProviderName='Microsoft-Windows-Kernel-General'; Id=12; StartTime=$sejak}
$mac = ''; if ($net.Count) { $mac = $net[0].MACAddress }
$uuid = (wmi Win32_ComputerSystemProduct).UUID

$d = @{
  jam_nyala_minggu = $jam
  disk_smart = ($smart -join '; '); ssd_sehat_persen = (minimal $sehat); disk_jam_nyala = (maksimal $jamDisk)
  disk_suhu_c = (maksimal $suhu); disk_tulis_tb = (maksimal $tulis); disk_error_media = $errMedia
  baterai_sehat_persen = $bat; baterai_siklus = $siklus; bsod_30_hari = $bsod; whea_30_hari = $whea
  disk_event_30_hari = $errDisk; ram_modul = ($modul -join '; '); gpu = ($gpu -join '; ')
  app_crash_30_hari = $appCrash; os_install = $(if ($os.InstallDate) { ("$($os.InstallDate)").Substring(0,8) })
  volume = ($volume -join '; '); inti_cpu = $cpu.NumberOfCores
  beban_cpu_rata = (rata $sCpu); beban_cpu_maks = $(if ($sCpu.Count) { ($sCpu | Measure-Object -Maximum).Maximum })
  beban_ram_persen = (rata $sRam); beban_disk_persen = (rata $sDisk); beban_gpu_persen = (rata $sGpu)
  app_top_cpu = ($topCpu -join '; '); app_top_ram = ($topRam -join '; '); app_sering_dipakai = ($aplSering -join '; ')
  boot_30_hari = $boot30; mac = $mac; uuid = $uuid
  hak_admin = $(if ($admin) { 'ya' } else { 'tidak' })
  lab = $lab; nama_komputer = $env:COMPUTERNAME; merek = $cs.Manufacturer; model = $cs.Model
  nomor_seri = $bios.SerialNumber; cpu = "$($cpu.Name)".Trim(); ram_gb = [math]::Round($cs.TotalPhysicalMemory/1GB)
  disk = ($disk -join '; '); sisa_c_gb = [math]::Round($c.FreeSpace/1GB); os = $os.Caption
  tanggal_bios = $(if ($bios.ReleaseDate) { "$($bios.ReleaseDate)".Substring(0,8) })
  jaringan = $(if ($net) { 'ya' } else { 'tidak' })
  monitor = @(wmi Win32_DesktopMonitor).Count; keyboard = @(wmi Win32_Keyboard).Count; mouse = @(wmi Win32_PointingDevice).Count
  perangkat_error = ($bad -join '; '); uptime_jam = [math]::Round(((Get-Date) - $boot).TotalHours); crash_30_hari = $crash
}
Write-Host 'Data yang dikirim:'
$d.GetEnumerator() | Sort-Object Name | ForEach-Object { Write-Host ('  {0,-16} {1}' -f $_.Name, $_.Value) }

try { [Net.ServicePointManager]::SecurityProtocol = 3072 } catch {}
function kirim($data) {
  $form = New-Object System.Collections.Specialized.NameValueCollection
  $form.Add('token', $token)
  foreach ($k in $data.Keys) { $form.Add($k, "$($data[$k])") }
  try { [void](New-Object Net.WebClient).UploadValues($server, $form); return $true }
  catch { $script:err = $_.Exception.Message; return $false }
}
$folder = Split-Path $env:SELF
$cadangan = Join-Path $folder 'cadangan_scan.csv'

# Kirim dulu sisa cadangan dari pemakaian tanpa internet. Dihapus hanya bila semua baris terkirim.
if (Test-Path $cadangan) {
  $sisa = 0
  foreach ($baris in @(Import-Csv $cadangan)) {
    $h = @{}; $baris.PSObject.Properties | ForEach-Object { $h[$_.Name] = $_.Value }
    if (-not (kirim $h)) { $sisa++ }
  }
  if ($sisa -eq 0) { Remove-Item $cadangan -Force; Write-Host 'Cadangan lama terkirim dan dihapus.' }
}

$aman = $false
if (kirim $d) { $aman = $true; Write-Host "`nTERKIRIM." -ForegroundColor Green }
else {
  $kolom = @($d.Keys | Sort-Object)
  $isi = @(New-Object PSObject -Property $d | Select-Object $kolom | ConvertTo-Csv -NoTypeInformation)
  try {
    if (-not (Test-Path $cadangan)) { Add-Content $cadangan $isi[0] -ErrorAction Stop; Add-Content $cadangan $isi[1] -ErrorAction Stop }
    else { @(Import-Csv $cadangan) + @(New-Object PSObject -Property $d) | Select-Object $kolom | Export-Csv $cadangan -NoTypeInformation -ErrorAction Stop }
    $aman = $true
    Write-Host "`nGAGAL kirim ($err). Disimpan di $cadangan" -ForegroundColor Yellow
  } catch { Write-Host "`nGAGAL kirim dan GAGAL menyimpan cadangan. Skrip tidak dihapus." -ForegroundColor Red }
}

if ($aman -and $hapus -eq '1') {
  Write-Host 'Skrip ini akan dihapus dari komputer ini.'
  exit 10
}
exit 0
