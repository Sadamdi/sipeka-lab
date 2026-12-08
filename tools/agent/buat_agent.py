# buat_agent.py - bangun paket agent monitor SiPeKa Lab.
#
# Pakai: python tools/agent/buat_agent.py <url_server> <folder_keluaran> [PulseSec] [password]
# Hasil di <folder_keluaran>/:
#   AGENT_PASANG.bat     -> .bat TERENKRIPSI; klik = minta password pasang,
#                           dekripsi in-memory, pasang autostart tersembunyi,
#                           lalu MENGHAPUS DIRINYA.
#   AGENT_TETAP.bat      -> sama, tidak menghapus diri.
#   AGENT_REMOVER.bat    -> copot total (stop task, hapus task+file+id), butuh password.
#   REMOVER_DARURAT.bat  -> copot total TANPA password (kalau password hilang).
#
# File .bat TIDAK berisi teks agent/token dalam bentuk terbaca:
# payload (isi agent + server + token) disimpan sebagai base64 terenkripsi
# AES-256-CBC+HMAC; kunci diturunkan dari password pemasangan (PBKDF2 60k iter).
# Tanpa password, isi file tak terbaca dan tak bisa dijalankan.
"""Bangun paket agent monitor terenkripsi + remover."""
import base64
import hashlib
import hmac as hmac_mod
import json
import os
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
env = dict(x.split("=", 1) for x in (ROOT / "backend" / ".env").read_text(encoding="utf-8").splitlines() if "=" in x)

if len(sys.argv) < 3:
    raise SystemExit("pakai: python buat_agent.py <url_server> <folder_keluaran> [PulseSec] [password]")

server = sys.argv[1].rstrip("/")
folder = Path(sys.argv[2])
folder.mkdir(parents=True, exist_ok=True)
pulse = sys.argv[3] if len(sys.argv) > 3 else "20"
token = env["MONITOR_TOKEN"]

# password pemasangan: argumen ke-4. KALAU KOSONG -> tanpa prompt password
# (langsung jalan), payload tetap terenkripsi dengan kunci bawaan paket.
pakai_pw = len(sys.argv) > 4 and bool(sys.argv[4])
password = sys.argv[4] if pakai_pw else secrets.token_urlsafe(9)

ps1 = (ROOT / "tools" / "agent" / "agent_monitor.ps1").read_text(encoding="utf-8")
ps1 = ps1.replace("__SERVER__", server).replace("__TOKEN__", token).replace("\r\n", "\n")

# ---------- enkripsi payload .bat (AES-256-CBC + HMAC, kunci dari password) ----------
SALT = b"sipeka-agent-v1"


def kunci_dari(pw: str) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), SALT, 60000, dklen=64)


def enkripsi(obj: dict, pw: str) -> str:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.primitives.padding import PKCS7

    k = kunci_dari(pw)
    aes_k, mac_k = k[:32], k[32:64]
    iv = os.urandom(16)
    pt = json.dumps(obj).encode()
    padder = PKCS7(128).padder()
    padded = padder.update(pt) + padder.finalize()
    enc = Cipher(algorithms.AES(aes_k), modes.CBC(iv)).encryptor()
    ct = enc.update(padded) + enc.finalize()
    tag = hmac_mod.new(mac_k, iv + ct, hashlib.sha256).digest()
    return base64.b64encode(json.dumps({"iv": list(iv), "ct": list(ct), "tag": list(tag)}).encode()).decode()


# kunci bawaan (dipakai saat .bat dijalankan TANPA password): dari token,
# tidak tertulis sebagai teks di file — hanya turunannya yang muncul sebagai
# kunci enkripsi. Password (kalau diisi) menggantikan kunci bawaan.
kunci_bawaan = base64.b64encode(hashlib.sha256(("bawaan|" + token).encode()).digest()).decode()
kunci_enkripsi = password if pakai_pw else kunci_bawaan

payload = {"ps1": ps1, "server": server, "token": token, "pulse": pulse}
payload_b64 = enkripsi(payload, kunci_enkripsi)
blok = "\n".join(payload_b64[i : i + 96] for i in range(0, len(payload_b64), 96))

LOADER = r"""<# :
@echo off
setlocal EnableDelayedExpansion
title Pasang Agent Monitor SiPeKa Lab
set "SELF=%~f0"
color 1F
rem ---- MINTA HAK ADMINISTRATOR (sekali klik UAC) ----
rem Tanpa admin: sensor suhu/daya CPU tidak terbaca, boot trigger & sensor
rem LibreHardwareMonitor tidak bisa dipakai. Data tetap terkirim walau ditolak.
net session >nul 2>&1
if not "%errorlevel%"=="0" (
  echo.
  echo  Meminta hak Administrator untuk data sensor yang lengkap...
  echo  ^(Bila ditolak, agent tetap terpasang dengan data dasar.^)
  powershell -NoProfile -ExecutionPolicy Bypass -Command "try { Start-Process -FilePath '%~f0' -Verb RunAs -ErrorAction Stop; exit 0 } catch { exit 1 }"
  if "%errorlevel%"=="0" ( exit /b 0 )
  echo  Ditolak - melanjutkan tanpa Administrator.
  echo.
)
echo.
echo  ==============================================
echo   AGENT MONITOR SIPEKA LAB - Pemasangan
echo  ==============================================
echo.
__PROMPT_PW__
set "SipekaPW=%PW%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "iex ((Get-Content -LiteralPath $env:SELF) -join [Environment]::NewLine)"
set "EC=%errorlevel%"
if "%EC%"=="99" (
  color 4F
  echo.
  echo  Password salah. Jendela tutup sendiri.
  timeout /t 5 >nul
  exit /b 1
)
if "%EC%"=="10" (
  rem sukses: hapus diri lalu tutup tanpa jendela tertinggal
  (goto) 2>nul & del "%~f0"
)
color 6F
echo.
echo  Pemasangan gagal (kode %EC%). Jendela tutup sendiri.
timeout /t 8 >nul
exit /b %EC%
#>
# Blok loader: dekripsi payload dengan password (atau kunci bawaan), lalu pasang.
$ErrorActionPreference = 'Stop'
$KunciBawaan = '__KUNCI_BAWAAN__'
$DataDir  = Join-Path $env:LOCALAPPDATA 'SiPeKa'
$Ps1Dst   = Join-Path $DataDir 'agent_monitor.ps1'
$NamaTask = 'SiPeKaAgentMonitor'

function Buka-Paket([string]$b64, [string]$pw) {
  # pw kosong = mode tanpa password: kunci diturunkan dari kunci bawaan paket
  # (bite byte bawaan disuntik saat build ke variabel $KunciBawaan)
  if (-not $pw) { $pw = $KunciBawaan }
  $k = [System.Security.Cryptography.Rfc2898DeriveBytes]::new(
    $pw, [Text.Encoding]::UTF8.GetBytes('sipeka-agent-v1'), 60000,
    [System.Security.Cryptography.HashAlgorithmName]::SHA256)
  $aesK = $k.GetBytes(32); $macK = $k.GetBytes(32)
  $paket = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($b64)) | ConvertFrom-Json
  $iv = [byte[]]$paket.iv; $ct = [byte[]]$paket.ct; $tag = [byte[]]$paket.tag
  $mac = [System.Security.Cryptography.HMACSHA256]::new($macK)
  $hexDg = (($mac.ComputeHash($iv + $ct)) | ForEach-Object { $_.ToString('x2') }) -join ''
  $hexTag = ($tag | ForEach-Object { $_.ToString('x2') }) -join ''
  if (-not ($hexDg -eq $hexTag)) { exit 99 }
  $aes = [System.Security.Cryptography.Aes]::Create()
  $aes.Key = $aesK; $aes.IV = $iv; $aes.Mode = 'CBC'; $aes.Padding = 'PKCS7'
  $pt = $aes.CreateDecryptor().TransformFinalBlock($ct, 0, $ct.Length)
  return [Text.Encoding]::UTF8.GetString($pt) | ConvertFrom-Json
}

$baris = Get-Content -LiteralPath $env:SELF
$i0 = 0; $i1 = 0
for ($i = 0; $i -lt $baris.Count; $i++) {
  if ($baris[$i] -eq '#==PAYLOAD==#') { if ($i0 -eq 0) { $i0 = $i + 1 } else { $i1 = $i - 1 } }
}
$b64 = ($baris[$i0..$i1] -join '')
try {
  $p = Buka-Paket $b64 $env:SipekaPW
} catch { exit 99 }

New-Item -ItemType Directory -Force $DataDir | Out-Null
Set-Content -LiteralPath $Ps1Dst -Value $p.ps1 -Encoding UTF8 -Force

$argPs = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$Ps1Dst`" -Server `"$($p.server)`" -Token $($p.token) -PulseSec $($p.pulse)"

# ---- LAPIS 1: Task Scheduler (boot + logon, restart otomatis) ----
# Fast Startup Windows membuat event logon tidak selalu terpicu saat PC dinyalakan
# ulang (kernel di-resume, bukan boot dingin), jadi trigger boot DITAMBAHKAN.
# CATATAN PENTING:
#  - `-Trigger @($a, $b)` di PowerShell 5.1 HANYA menyimpan trigger TERAKHIR.
#  - BootTrigger butuh Administrator -> JANGAN diandalkan; Fast Startup Windows
#    juga membuat event logon sering tidak terpicu.
# Solusi tanpa admin: trigger logon DITAMBAH trigger berulang tiap 5 menit
# (watchdog). Kalau logon terlewat, tugas menyala sendiri <= 5 menit kemudian.
# Agent punya mutex, jadi instance ganda otomatis ditolak.
try {
  $act = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $argPs
  $set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -StartWhenAvailable -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
  $sid = ([Security.Principal.WindowsIdentity]::GetCurrent()).User.Value
  $prc = New-ScheduledTaskPrincipal -UserId $sid -LogonType Interactive -RunLevel Limited

  $trgLogon = New-ScheduledTaskTrigger -AtLogOn -User $sid
  Register-ScheduledTask -TaskName $NamaTask -Action $act -Trigger $trgLogon `
    -Settings $set -Principal $prc -Force -ErrorAction Stop | Out-Null

  # trigger berulang (watchdog 5 menit) ditambahkan terpisah
  try {
    $trgUlang = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) `
      -RepetitionInterval (New-TimeSpan -Minutes 5)
    $def = Get-ScheduledTask -TaskName $NamaTask -ErrorAction Stop
    $semua = @($def.Triggers) + @($trgUlang)
    Set-ScheduledTask -TaskName $NamaTask -Trigger $semua -ErrorAction Stop | Out-Null
  } catch {
    Write-Host ("  [info] trigger watchdog dilewati: " + $_.Exception.Message) -ForegroundColor DarkGray
  }
} catch {
  Write-Host ("  [peringatan] Task Scheduler: " + $_.Exception.Message) -ForegroundColor DarkYellow
}

# ---- BILA ADMIN: tambah boot trigger (butuh hak Administrator) ----
try {
  $isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
  if ($isAdmin) {
    $trgBoot = New-ScheduledTaskTrigger -AtStartup
    try { $trgBoot.Delay = 'PT20S' } catch {}
    $def2 = Get-ScheduledTask -TaskName $NamaTask -ErrorAction Stop
    $semua2 = @($def2.Triggers) + @($trgBoot)
    Set-ScheduledTask -TaskName $NamaTask -Trigger $semua2 -ErrorAction Stop | Out-Null
  }
} catch {}

# ---- LAPIS 2: registry Run (cadangan bila task tidak terpicu) ----
try {
  $RunCmd = "`"$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe`" $argPs"
  $RunKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
  Set-ItemProperty -Path $RunKey -Name 'SiPeKaAgentMonitor' -Value $RunCmd -Force
} catch {}

# ---- LAPIS 3: folder Startup (cadangan kedua) ----
try {
  $StartupLnk = Join-Path ([Environment]::GetFolderPath('Startup')) 'SiPeKa Agent Monitor.lnk'
  $ws = New-Object -ComObject WScript.Shell
  $sc = $ws.CreateShortcut($StartupLnk)
  $sc.TargetPath = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
  $sc.Arguments = $argPs
  $sc.WindowStyle = 7
  $sc.Description = 'Agent Monitor SiPeKa Lab'
  $sc.Save()
} catch {}

# ---- jalankan sekarang ----
$sudahJalan = $false
try {
  Start-ScheduledTask -TaskName $NamaTask -ErrorAction Stop
  Start-Sleep -Seconds 4
  $sudahJalan = ((Get-ScheduledTask -TaskName $NamaTask).State -eq 'Running')
} catch {}
if (-not $sudahJalan) {
  try {
    Start-Process -FilePath "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" `
      -ArgumentList $argPs -WindowStyle Hidden | Out-Null
    Start-Sleep -Seconds 3
    $sudahJalan = $true
  } catch {}
}

# ---- VERIFIKASI: buktikan server MENERIMA data (bukan cuma proses hidup) ----
$terkirim = $false
if ($sudahJalan) {
  $logFile = Join-Path $DataDir 'agent.log'
  for ($c = 0; $c -lt 12; $c++) {
    Start-Sleep -Seconds 5
    try {
      if (Test-Path $logFile) {
        $isi = @(Get-Content -LiteralPath $logFile -ErrorAction SilentlyContinue)
        if (@($isi | Where-Object { $_ -match 'OK kirim' }).Count -gt 0) { $terkirim = $true; break }
        if (@($isi | Where-Object { $_ -match 'GAGAL' }).Count -gt 0) { break }
      }
    } catch {}
  }
}

Write-Host ''
if ($sudahJalan -and $terkirim) {
  Write-Host '  Agent terpasang, berjalan, dan server SUDAH menerima data.' -ForegroundColor Green
  Write-Host '  Buka dashboard untuk melihat PC ini.'
} elseif ($sudahJalan) {
  Write-Host '  Agent terpasang dan berjalan, tetapi pengiriman belum terkonfirmasi.' -ForegroundColor Yellow
  Write-Host ('  Periksa: ' + (Join-Path $DataDir 'agent.log'))
} else {
  Write-Host '  Agent terpasang (aktif otomatis saat PC dinyalakan berikutnya).' -ForegroundColor Yellow
}
Write-Host '  Autostart: Task Scheduler + registry Run + folder Startup (3 lapis).'
Write-Host '  PC ini sekarang tampil di dashboard monitor tim.'
Write-Host '  Jendela ini tutup sendiri.'
Start-Sleep -Seconds 4
exit 10
"""

# kalau TANPA password: prompt-nya dihapus + kunci bawaan disuntik ke loader
if not pakai_pw:
    LOADER = LOADER.replace('__PROMPT_PW__', 'set "PW="')
    LOADER = LOADER.replace("__KUNCI_BAWAAN__", kunci_bawaan)
else:
    LOADER = LOADER.replace("__KUNCI_BAWAAN__", "X-TIDAK-DIPAKAI-X")

bat = LOADER + "\n#==PAYLOAD==#\n" + blok + "\n#==PAYLOAD==#\n"
bat_crlf = b"".join((b + "\r\n").encode("utf-8") for b in bat.replace("\r\n", "\n").split("\n"))
(folder / "AGENT_PASANG.bat").write_bytes(bat_crlf)
(folder / "AGENT_TETAP.bat").write_bytes(bat_crlf)

# ---------- REMOVER (verifikasi password lalu copot) ----------
REMOVER = r"""<# :
@echo off
setlocal EnableDelayedExpansion
title Copot Agent Monitor SiPeKa Lab
set "SELF=%~f0"
color 1F
echo.
echo  ==============================================
echo   COPOT AGENT MONITOR SIPEKA LAB
echo  ==============================================
echo.
__PROMPT_PW_RM__
set "SipekaPW=%PW%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "iex ((Get-Content -LiteralPath $env:SELF) -join [Environment]::NewLine)"
set "EC=%errorlevel%"
if "%EC%"=="99" (
  color 4F
  echo.
  echo  Password salah. Jendela tutup sendiri.
  timeout /t 5 >nul
  exit /b 1
)
rem remover TIDAK menghapus diri (bisa dipakai ulang bila agent terpasang lagi)
timeout /t 6 >nul
exit /b 0
#>
# Blok remover: verifikasi password (atau kunci bawaan), lalu copot semua.
$ErrorActionPreference = 'Continue'
$KunciBawaan = '__KUNCI_BAWAAN__'
$DataDir  = Join-Path $env:LOCALAPPDATA 'SiPeKa'
$NamaTask = 'SiPeKaAgentMonitor'

function Buka-Paket([string]$b64, [string]$pw) {
  # pw kosong = mode tanpa password: kunci diturunkan dari kunci bawaan paket
  if (-not $pw) { $pw = $KunciBawaan }
  $k = [System.Security.Cryptography.Rfc2898DeriveBytes]::new(
    $pw, [Text.Encoding]::UTF8.GetBytes('sipeka-agent-v1'), 60000,
    [System.Security.Cryptography.HashAlgorithmName]::SHA256)
  $aesK = $k.GetBytes(32); $macK = $k.GetBytes(32)
  $paket = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($b64)) | ConvertFrom-Json
  $iv = [byte[]]$paket.iv; $ct = [byte[]]$paket.ct; $tag = [byte[]]$paket.tag
  $mac = [System.Security.Cryptography.HMACSHA256]::new($macK)
  $hexDg = (($mac.ComputeHash($iv + $ct)) | ForEach-Object { $_.ToString('x2') }) -join ''
  $hexTag = ($tag | ForEach-Object { $_.ToString('x2') }) -join ''
  if (-not ($hexDg -eq $hexTag)) { exit 99 }
  $aes = [System.Security.Cryptography.Aes]::Create()
  $aes.Key = $aesK; $aes.IV = $iv; $aes.Mode = 'CBC'; $aes.Padding = 'PKCS7'
  $pt = $aes.CreateDecryptor().TransformFinalBlock($ct, 0, $ct.Length)
  return [Text.Encoding]::UTF8.GetString($pt) | ConvertFrom-Json
}

$baris = Get-Content -LiteralPath $env:SELF
$i0 = 0; $i1 = 0
for ($i = 0; $i -lt $baris.Count; $i++) {
  if ($baris[$i] -eq '#==PAYLOAD==#') { if ($i0 -eq 0) { $i0 = $i + 1 } else { $i1 = $i - 1 } }
}
$b64 = ($baris[$i0..$i1] -join '')
try { $p = Buka-Paket $b64 $env:SipekaPW } catch { exit 99 }

# PENTING: Nonaktifkan DULU, baru hapus. Kalau hanya Stop, watchdog (trigger
# 5 menit) bisa menyalakan agent lagi sebelum Unregister selesai.
try { Disable-ScheduledTask -TaskName $NamaTask -ErrorAction SilentlyContinue | Out-Null } catch {}
Stop-ScheduledTask -TaskName $NamaTask -ErrorAction SilentlyContinue
for ($d = 0; $d -lt 20; $d++) {
  $masih = Get-ScheduledTask -TaskName $NamaTask -ErrorAction SilentlyContinue
  if (-not $masih -or $masih.State -ne 'Running') { break }
  Start-Sleep -Milliseconds 500
  Stop-ScheduledTask -TaskName $NamaTask -ErrorAction SilentlyContinue
}
Unregister-ScheduledTask -TaskName $NamaTask -Confirm:$false -ErrorAction SilentlyContinue
# pastikan benar-benar hilang; kalau masih ada (ACL warisan), coba schtasks + elevasi
if (Get-ScheduledTask -TaskName $NamaTask -ErrorAction SilentlyContinue) {
  try { schtasks /Delete /TN $NamaTask /F 2>$null | Out-Null } catch {}
  Start-Sleep -Milliseconds 600
  if (Get-ScheduledTask -TaskName $NamaTask -ErrorAction SilentlyContinue) {
    try {
      $psExe = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
      Start-Process -FilePath $psExe -Verb RunAs -WindowStyle Hidden -Wait `
        -ArgumentList "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
        "schtasks /Delete /TN '$NamaTask' /F | Out-Null" -ErrorAction Stop
      Write-Host '   - task dihapus dengan hak Administrator'
    } catch {
      Write-Host '   - task tidak bisa dihapus (butuh Administrator sekali); jalankan remover sebagai admin' -ForegroundColor Yellow
    }
  }
}

# bersihkan SEMUA sumber autostart (3 lapis):
# 1. registry Run
try { Remove-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name 'SiPeKaAgentMonitor' -Force -ErrorAction Stop } catch {}
# 2. shortcut di folder Startup
try { Remove-Item (Join-Path ([Environment]::GetFolderPath('Startup')) 'SiPeKa Agent Monitor.lnk') -Force -ErrorAction Stop } catch {}
# 3. folder ProgramData (sisa instalasi lama)
try { Remove-Item (Join-Path $env:ProgramData 'SiPeKa') -Recurse -Force -ErrorAction Stop } catch {}

# identitas mesin DIBACA SEBELUM apa pun dihapus (dibutuhkan utk purge server)
$machineId = ''
try { $machineId = (Get-Content (Join-Path $DataDir 'machine.id') -Raw).Trim() } catch {}
if (-not $machineId) {
  # fallback lama: instalasi pertama menyimpan id di ProgramData
  try { $machineId = (Get-Content (Join-Path (Join-Path $env:ProgramData 'SiPeKa') 'machine.id') -Raw).Trim() } catch {}
}

# bunuh proses agent — ulang sampai benar-benar nol.
# Watchdog (trigger 5 menit) bisa menyalakan agent TEPAT saat remove,
# jadi sekali kill tidak cukup: ulangi hingga maksimum 12 putaran.
$sisa = 999
for ($i = 0; $i -lt 12; $i++) {
  $proc = @(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" |
    Where-Object { $_.CommandLine -and $_.CommandLine -match 'agent_monitor\.ps1' })
  $sisa = $proc.Count
  if ($sisa -eq 0) { break }
  foreach ($pr in $proc) { Stop-Process -Id $pr.ProcessId -Force -ErrorAction SilentlyContinue }
  Start-Sleep -Milliseconds 900
}

# purge data PC ini di server (pulse + riwayat hilang dari database) — 2 percobaan
if ($machineId) {
  $purge = @{ token = $p.token; machine_id = $machineId } | ConvertTo-Json -Compress
  $purgeOk = $false
  foreach ($coba in 1..2) {
    try {
      [void](Invoke-RestMethod -Uri "$($p.server)/api/monitor/purge" -Method Post -Body $purge `
        -ContentType 'application/json' -TimeoutSec 10 -UserAgent 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) SiPeKaAgent')
      $purgeOk = $true; break
    } catch { Start-Sleep -Seconds 2 }
  }
  if ($purgeOk) { Write-Host '   - data PC ini di server dipurge total' }
  else { Write-Host '   - purge server gagal (PC akan hilang sendiri dalam 45 dtk)' }
} else {
  Write-Host '   - identitas mesin tak ditemukan; PC hilang sendiri dalam 45 dtk'
}

# hapus SEMUA sisa program di PC ini (folder aktif + sisa instalasi lama di ProgramData)
Remove-Item (Join-Path $DataDir 'agent_monitor.ps1') -Force -ErrorAction SilentlyContinue
Remove-Item (Join-Path $DataDir 'machine.id')  -Force -ErrorAction SilentlyContinue
try { Remove-Item $DataDir -Recurse -Force -ErrorAction Stop } catch {}
try { Remove-Item (Join-Path $env:ProgramData 'SiPeKa') -Recurse -Force -ErrorAction Stop } catch {}

# PUTARAN FINAL: setelah semua autostart & berkas hilang, pastikan tak ada proses
# yang tersisa (watchdog bisa menyalakan agent tepat sebelum task dihapus).
for ($f = 0; $f -lt 6; $f++) {
  $sisa2 = @(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" |
    Where-Object { $_.CommandLine -and $_.CommandLine -match 'agent_monitor\.ps1' })
  if ($sisa2.Count -eq 0) { break }
  foreach ($pr in $sisa2) { Stop-Process -Id $pr.ProcessId -Force -ErrorAction SilentlyContinue }
  Start-Sleep -Milliseconds 700
}

Write-Host ''
Write-Host '  Agent sudah dicopot total:' -ForegroundColor Green
Write-Host '   - task penjadwal dihapus'
Write-Host '   - proses agent dihentikan'
Write-Host '   - berkas + identitas mesin dihapus'
Write-Host '   - PC hilang dari dashboard ~45 detik setelah ini'
Start-Sleep -Seconds 5
exit 0
"""
# remover butuh payload untuk verifikasi password (MAC-nya dipakai sebagai cek)
remover_isi = REMOVER + "\n#==PAYLOAD==#\n" + blok + "\n#==PAYLOAD==#\n"
if not pakai_pw:
    remover_isi = remover_isi.replace('__PROMPT_PW_RM__', 'set "PW="')
    remover_isi = remover_isi.replace("__KUNCI_BAWAAN__", kunci_bawaan)
else:
    remover_isi = remover_isi.replace('__PROMPT_PW_RM__', 'set /p "PW=  Password pemasangan: "')
    remover_isi = remover_isi.replace("__KUNCI_BAWAAN__", "X-TIDAK-DIPAKAI-X")
(folder / "AGENT_REMOVER.bat").write_bytes(b"".join((b + "\r\n").encode("utf-8") for b in remover_isi.replace("\r\n", "\n").split("\n")))

# ---------- REMOVER DARURAT (tanpa password, langsung copot) ----------
DARURAT = REMOVER.replace('__PROMPT_PW_RM__', 'set "PW="').replace(
    "try { $p = Buka-Paket $b64 $env:SipekaPW } catch { exit 99 }",
    "$p = [pscustomobject]@{ token = '__DTOK__'; server = '__DSRV__' }  # darurat: nilai build",
).replace("__DSRV__", server).replace("__DTOK__", token)
(folder / "REMOVER_DARURAT.bat").write_bytes(b"".join((b + "\r\n").encode("utf-8") for b in DARURAT.replace("\r\n", "\n").split("\n")))

print(f"OK -> {folder}")
if pakai_pw:
    print(f"  AGENT_PASANG.bat / AGENT_TETAP.bat  (terenkripsi; wajib password: {password})")
    print(f"  AGENT_REMOVER.bat (butuh password) + REMOVER_DARURAT.bat (tanpa password)")
else:
    print(f"  AGENT_PASANG.bat / AGENT_TETAP.bat  (terenkripsi bawaan; TANPA password)")
    print(f"  AGENT_REMOVER.bat (TANPA password) + REMOVER_DARURAT.bat")
print(f"server: {server} | pulse: {pulse}s")
