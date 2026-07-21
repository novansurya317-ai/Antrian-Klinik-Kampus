# Sistem Informasi Antrian Klinik/Poliklinik Kampus

Aplikasi web sederhana berbasis **Python Flask** untuk mengelola antrian pasien
di klinik/poliklinik kampus. Dibuat untuk memenuhi tugas UAS Berbasis Project
mata kuliah Pengantar Pemrograman.

## Fitur

- Halaman publik: pendaftaran antrian mandiri + tampilan antrian berjalan
- Login admin (session-based) dengan proteksi halaman dashboard
- CRUD data pasien
- Manajemen antrian (panggil, selesai, batal, hapus)
- Dashboard admin dengan kartu ringkasan statistik
- Laporan/statistik dengan grafik (kunjungan harian & per jenis layanan)
- Validasi input sisi client dan server
- Flash message untuk setiap aksi

## Teknologi

- Python 3 + Flask
- SQLite (bawaan Python, tanpa instalasi tambahan)
- Bootstrap 5 (CDN)
- Chart.js (CDN)

## Cara Instalasi & Menjalankan

1. **Clone / download** folder project ini.

2. **Buat virtual environment** (disarankan):
   ```bash
   python -m venv venv
   ```
   Aktifkan:
   - Windows: `venv\Scripts\activate`
   - macOS/Linux: `source venv/bin/activate`

3. **Install dependensi**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Jalankan aplikasi**:
   ```bash
   python app.py
   ```
   Database `database.db` akan otomatis dibuat beserta tabel dan akun admin
   default saat aplikasi pertama kali dijalankan.

5. **Akses di browser**:
   ```
   http://127.0.0.1:5000
   ```

## Akun Admin Default

- Username: `admin`
- Password: `admin123`

> ⚠️ Segera ganti password ini sebelum deploy ke publik (bisa dengan
> menambahkan fitur ganti password, atau update manual lewat database).

## Struktur Folder

```
antrian_klinik/
├── app.py              # Routing utama aplikasi
├── database.py         # Koneksi & inisialisasi database
├── requirements.txt    # Daftar dependensi Python
├── database.db         # Dibuat otomatis saat pertama dijalankan
├── static/
│   └── css/style.css
└── templates/
    ├── base.html
    ├── index.html
    ├── login.html
    ├── dashboard.html
    ├── laporan.html
    ├── pasien/
    │   ├── list.html
    │   └── form.html
    └── antrian/
        ├── list.html
        └── form.html
```

## Catatan Pengembangan Lanjutan

- Tambah fitur ganti password admin
- Tambah role multi-petugas (dokter/perawat)
- Tambah notifikasi WhatsApp/SMS saat nomor antrian dipanggil
- Tambah export laporan ke PDF/Excel
