"""
database.py
Modul untuk koneksi ke database SQLite dan inisialisasi skema tabel.
"""

import sqlite3
from werkzeug.security import generate_password_hash

DATABASE = "database.db"


def get_db():
    """Membuka koneksi baru ke database dengan row_factory agar hasil query
    bisa diakses seperti dictionary (row['nama'])."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Membuat tabel-tabel yang dibutuhkan jika belum ada,
    serta membuat akun admin default jika tabel admin masih kosong."""
    conn = get_db()
    cur = conn.cursor()

    # Tabel admin/petugas untuk login
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS admin (
            id_admin INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(50) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            nama_lengkap VARCHAR(100)
        )
        """
    )

    # Tabel pasien
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS pasien (
            id_pasien INTEGER PRIMARY KEY AUTOINCREMENT,
            nim_nip VARCHAR(30),
            nama VARCHAR(100) NOT NULL,
            jenis_kelamin VARCHAR(20),
            no_hp VARCHAR(20),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    # Tabel antrian, berelasi ke pasien (one-to-many)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS antrian (
            id_antrian INTEGER PRIMARY KEY AUTOINCREMENT,
            id_pasien INTEGER NOT NULL,
            nomor_antrian VARCHAR(10) NOT NULL,
            keluhan TEXT,
            jenis_layanan VARCHAR(50) NOT NULL,
            status VARCHAR(20) NOT NULL DEFAULT 'menunggu',
            waktu_daftar DATETIME DEFAULT CURRENT_TIMESTAMP,
            waktu_dipanggil DATETIME,
            waktu_selesai DATETIME,
            FOREIGN KEY (id_pasien) REFERENCES pasien (id_pasien) ON DELETE CASCADE
        )
        """
    )

    # Seed akun admin default
    cur.execute("SELECT COUNT(*) AS total FROM admin")
    total_admin = cur.fetchone()["total"]
    if total_admin == 0:
        default_password = generate_password_hash("admin123")
        cur.execute(
            "INSERT INTO admin (username, password, nama_lengkap) VALUES (?, ?, ?)",
            ("admin", default_password, "Administrator Klinik"),
        )

    conn.commit()
    conn.close()
