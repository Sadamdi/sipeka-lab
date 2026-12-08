# SiPeKa Lab - pendataan komputer laboratorium (hanya membaca, tidak mengubah apa pun).
# Dibaca: merek, model, nomor seri, CPU, RAM, disk, OS, tanggal BIOS, status jaringan, perangkat bermasalah.
# Tidak dibaca: berkas, nama pengguna, riwayat, kata sandi. Tidak mengirim apa pun ke internet.
param([string]$Out = (Join-Path $PSScriptRoot 'data_komputer.csv'), [string]$Kode, [string]$Lab)
$ErrorActionPreference = 'SilentlyContinue'

Write-Host "=== Pendataan Komputer SiPeKa Lab ===`n"
if (-not $Kode) { $Kode = Read-Host 'Kode aset (lihat stiker; kosong = nama komputer)' }
if (-not $Lab)  { $Lab  = Read-Host 'Nama lab' }
if (-not $Kode) { $Kode = $env:COMPUTERNAME }

$cs = Get-CimInstance Win32_ComputerSystem
$bios = Get-CimInstance Win32_BIOS
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$os = Get-CimInstance Win32_OperatingSystem
$disk = Get-PhysicalDisk | Where-Object BusType -ne 'USB' | ForEach-Object { "{0} {1}GB {2}" -f $_.MediaType, [math]::Round($_.Size/1GB), $_.HealthStatus }
if (-not $disk) { $disk = Get-CimInstance Win32_DiskDrive | Where-Object InterfaceType -ne 'USB' | ForEach-Object { "{0}GB {1}" -f [math]::Round($_.Size/1GB), $_.Status } }
$c = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
$net = Get-NetAdapter -Physical | Where-Object Status -eq 'Up'
$bad = Get-CimInstance Win32_PnPEntity | Where-Object { $_.ConfigManagerErrorCode -ne 0 }

$data = [pscustomobject][ordered]@{
    waktu_cek          = (Get-Date -Format 'yyyy-MM-dd HH:mm')
    kode_aset          = $Kode
    lab                = $Lab
    merek              = $cs.Manufacturer
    model              = $cs.Model
    nomor_seri         = $bios.SerialNumber
    cpu                = "$($cpu.Name)".Trim()
    ram_gb             = [math]::Round($cs.TotalPhysicalMemory/1GB)
    disk               = ($disk -join '; ')
    sisa_c_gb          = [math]::Round($c.FreeSpace/1GB)
    os                 = $os.Caption
    tanggal_bios       = $(if ($bios.ReleaseDate) { $bios.ReleaseDate.ToString('yyyy-MM-dd') })
    jaringan_aktif     = $(if ($net) { 'ya' } else { 'tidak' })
    jumlah_perangkat_error = @($bad).Count
    perangkat_error    = (($bad | ForEach-Object Name) -join '; ')
    catatan_manual     = ''
}
$data | Format-List
$data.catatan_manual = Read-Host 'Catatan pemeriksaan fisik (monitor, keyboard, mouse, dll.)'
try {
    $data | Export-Csv -Path $Out -Append -NoTypeInformation -Encoding UTF8 -ErrorAction Stop
    Write-Host "`nTersimpan di $Out"
} catch {
    Write-Host "`nGAGAL menyimpan (tutup CSV bila sedang dibuka di Excel): $($_.Exception.Message)" -ForegroundColor Red
}
