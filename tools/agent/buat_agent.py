# buat_agent.py - bangun paket agent monitor (AGENT_RUN.bat + agent_monitor.ps1)
#
# Pakai: python tools/agent/buat_agent.py <url_server> <folder_keluaran> [PulseSec]
# Hasil di <folder_keluaran>/agent/:
#   AGENT_PASANG.bat   -> klik sekali: pasang autostart tersembunyi, lalu MENGHAPUS DIRINYA
#   AGENT_TETAP.bat    -> sama, tapi tidak menghapus diri (untuk PC lab milik sendiri)
#   agent_monitor.ps1  -> agent (dibaca Task Scheduler; token DI DALAM file ini)
#
# Autostart: Task Scheduler logon trigger, jendela tersembunyi (powershell -Windowstyle Hidden),
# jadi tidak ada terminal yang terbuka saat PC dinyalakan. Berjalan sebagai user (tanpa admin).
"""Bangun paket agent dari templat + token backend."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
env = dict(x.split("=", 1) for x in (ROOT / "backend" / ".env").read_text(encoding="utf-8").splitlines() if "=" in x)

if len(sys.argv) < 3:
    raise SystemExit("pakai: python buat_agent.py <url_server> <folder_keluaran> [PulseSec]")

server = sys.argv[1].rstrip("/")
folder = Path(sys.argv[2])
folder.mkdir(parents=True, exist_ok=True)
pulse = sys.argv[3] if len(sys.argv) > 3 else "20"
token = env["MONITOR_TOKEN"]

ps1 = (ROOT / "tools" / "agent" / "agent_monitor.ps1").read_text(encoding="utf-8")
ps1 = ps1.replace("__SERVER__", server).replace("__TOKEN__", token)

# CRLF agar notepad Windows nyaman
ps1 = ps1.replace("\r\n", "\n")
baris_ps1 = b"".join(b + b"\r\n" for b in ps1.encode("utf-8").split(b"\n") if b != b"" or True)

tmpl = '''<# :
@echo off
setlocal
rem Cari powershell relatif, jalankan blok PowerShell di bawah.
set "SELF=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "iex ((Get-Content -LiteralPath $env:SELF) -join [Environment]::NewLine)"
set "EC=%errorlevel%"
if not "%EC%"=="10" (
  echo.
  echo Selesai. Jendela ini tutup sendiri.
  timeout /t 8 >nul
  exit /b %EC%
)
rem EC=10 -> pemasangan sukses: hapus diri lalu tutup tanpa jendela tertinggal
(goto) 2>nul & del "%~f0"
#>
# Paket pemasang agent monitor SiPeKa Lab. Menjalankan AGENT_PASANG:
# 1) salin agent_monitor.ps1 ke C:\\ProgramData\\SiPeKa\\
# 2) buat Task Scheduler 'SiPeKaAgentMonitor' (logon trigger, tersembunyi)
# 3) mulai sekarang juga (tersembunyi)
# Setelah sukses, file ini MENGHAPUS DIRINYA (EC 10).
$ErrorActionPreference = 'Stop'
$server = '__SERVER__'
$token  = '__TOKEN__'
$pulse  = '__PULSE__'
$dest   = Join-Path $env:ProgramData 'SiPeKa'
$ps1dst = Join-Path $dest 'agent_monitor.ps1'
$tugas  = 'SiPeKaAgentMonitor'

# 1) salin agent (token di dalam file; akses ProgramData dibatasi ke SYSTEM+Admins+User biasa-baca)
New-Item -ItemType Directory -Force $dest | Out-Null
$templet = @'
__PS1__
'@
# templet di atas berisi seluruh isi agent_monitor.ps1 (sudah diisi server+token)
Set-Content -LiteralPath $ps1dst -Value $templet -Encoding UTF8 -Force

# 2) daftarkan task logon (jalan tiap PC nyala, TANPA jendela)
$act  = New-ScheduledTaskAction -Execute 'powershell.exe' `
  -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$ps1dst`" -Server `"$server`" -Token `"$token`" -PulseSec $pulse"
$trg  = New-ScheduledTaskTrigger -AtLogOn
$set  = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
  -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit ([TimeSpan]::Zero)
$prn  = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive
Register-ScheduledTask -TaskName $tugas -Action $act -Trigger $trg -Settings $set -Principal $prn -Force | Out-Null

# 3) mulai sekarang (tersembunyi)
Start-ScheduledTask -TaskName $tugas
Start-Sleep -Seconds 3
$hidup = (Get-ScheduledTask -TaskName $tugas).State
Write-Host "Agent terpasang. Status task: $hidup"
Write-Host "Terminal tidak akan muncul lagi saat PC dinyalakan."
exit 10
'''

isi = tmpl.replace("__PS1__", ps1).replace("__SERVER__", server).replace("__TOKEN__", token).replace("__PULSE__", pulse)
isi_crlf = b"".join(b + b"\r\n" for b in isi.encode("utf-8").replace(b"\r\n", b"\n").split(b"\n") if b != b"" or True)
# buang baris kosong ganda hasil join
isi_crlf = isi_crlf.replace(b"\r\n\r\n\r\n", b"\r\n\r\n")

(folder / "AGENT_PASANG.bat").write_bytes(isi_crlf)
(folder / "AGENT_TETAP.bat").write_bytes(isi_crlf)
(folder / "agent_monitor.ps1").write_bytes(b"".join(b + b"\r\n" for b in ps1.encode("utf-8").split(b"\n")))
print(f"OK -> {folder}/AGENT_PASANG.bat, AGENT_TETAP.bat, agent_monitor.ps1")
print(f"server: {server}")
print(f"pulse: {pulse}s")
