# Notifikasi Pengingat Harian Faloma

Faloma mengirim notifikasi browser satu jam sebelum jadwal. Notifikasi tetap dapat muncul saat situs ditutup, selama browser memberi izin dan server memiliki proses terjadwal yang berjalan.

Push notification memerlukan:
- HTTPS untuk situs production
- Browser yang mendukung Web Push
- Kunci VAPID
- Command pengirim yang dijalankan setiap menit

## 1. Instal dependency

Buka terminal di folder project lalu jalankan:

```powershell
python -m pip install -r requirements.txt