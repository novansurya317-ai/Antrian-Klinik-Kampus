"""
app.py
Sistem Informasi Antrian Klinik/Poliklinik Kampus
Aplikasi utama Flask: routing untuk halaman publik, login admin,
dashboard, CRUD pasien, manajemen antrian, dan laporan/statistik.
"""

from datetime import datetime, date
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash

from database import get_db, init_db

app = Flask(__name__)
app.secret_key = "ganti-dengan-secret-key-yang-lebih-aman"  # TODO: ganti saat deploy

JENIS_LAYANAN = ["Umum", "Gigi", "Konsultasi Kesehatan", "Cek Tekanan Darah", "Lainnya"]
STATUS_LIST = ["menunggu", "dipanggil", "selesai", "batal"]


# ---------------------------------------------------------------------------
# Helper & Decorator
# ---------------------------------------------------------------------------
def login_required(f):
    """Decorator untuk melindungi halaman yang hanya boleh diakses admin
    yang sudah login (proteksi berbasis session)."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "admin_id" not in session:
            flash("Silakan login terlebih dahulu untuk mengakses halaman ini.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def generate_nomor_antrian(conn):
    """Membuat nomor antrian baru dengan format A001, A002, dst.
    Nomor di-reset setiap hari berdasarkan tanggal berjalan."""
    today = date.today().isoformat()
    cur = conn.execute(
        "SELECT COUNT(*) AS total FROM antrian WHERE date(waktu_daftar) = ?",
        (today,),
    )
    total_hari_ini = cur.fetchone()["total"]
    nomor_urut = total_hari_ini + 1
    return f"A{nomor_urut:03d}"


# ---------------------------------------------------------------------------
# Halaman Publik
# ---------------------------------------------------------------------------
@app.route("/", methods=["GET", "POST"])
def index():
    conn = get_db()

    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        nim_nip = request.form.get("nim_nip", "").strip()
        jenis_kelamin = request.form.get("jenis_kelamin", "").strip()
        no_hp = request.form.get("no_hp", "").strip()
        keluhan = request.form.get("keluhan", "").strip()
        jenis_layanan = request.form.get("jenis_layanan", "").strip()

        # Validasi sisi server
        errors = []
        if not nama:
            errors.append("Nama wajib diisi.")
        if not jenis_layanan:
            errors.append("Jenis layanan wajib dipilih.")
        if no_hp and not no_hp.isdigit():
            errors.append("Nomor HP hanya boleh berisi angka.")

        if errors:
            for e in errors:
                flash(e, "danger")
            conn.close()
            return redirect(url_for("index"))

        # Simpan data pasien baru
        cur = conn.execute(
            "INSERT INTO pasien (nim_nip, nama, jenis_kelamin, no_hp) VALUES (?, ?, ?, ?)",
            (nim_nip, nama, jenis_kelamin, no_hp),
        )
        id_pasien = cur.lastrowid

        # Buat nomor antrian & simpan data antrian
        nomor_antrian = generate_nomor_antrian(conn)
        conn.execute(
            """INSERT INTO antrian (id_pasien, nomor_antrian, keluhan, jenis_layanan, status)
               VALUES (?, ?, ?, ?, 'menunggu')""",
            (id_pasien, nomor_antrian, keluhan, jenis_layanan),
        )
        conn.commit()
        conn.close()

        flash(f"Pendaftaran berhasil! Nomor antrian Anda: {nomor_antrian}", "success")
        return redirect(url_for("index"))

    # GET: tampilkan antrian yang sedang berjalan hari ini
    today = date.today().isoformat()
    antrian_berjalan = conn.execute(
        """SELECT antrian.*, pasien.nama
           FROM antrian JOIN pasien ON antrian.id_pasien = pasien.id_pasien
           WHERE date(antrian.waktu_daftar) = ? AND antrian.status IN ('menunggu', 'dipanggil')
           ORDER BY antrian.id_antrian ASC""",
        (today,),
    ).fetchall()
    conn.close()

    return render_template(
        "index.html",
        antrian_berjalan=antrian_berjalan,
        jenis_layanan_list=JENIS_LAYANAN,
    )


# ---------------------------------------------------------------------------
# Login & Logout Admin
# ---------------------------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        conn = get_db()
        admin = conn.execute(
            "SELECT * FROM admin WHERE username = ?", (username,)
        ).fetchone()
        conn.close()

        if admin and check_password_hash(admin["password"], password):
            session["admin_id"] = admin["id_admin"]
            session["admin_nama"] = admin["nama_lengkap"]
            flash(f"Selamat datang, {admin['nama_lengkap']}!", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Username atau password salah.", "danger")
            return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Anda telah logout.", "info")
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Dashboard Admin
# ---------------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    today = date.today().isoformat()

    total_hari_ini = conn.execute(
        "SELECT COUNT(*) AS total FROM antrian WHERE date(waktu_daftar) = ?", (today,)
    ).fetchone()["total"]

    total_menunggu = conn.execute(
        "SELECT COUNT(*) AS total FROM antrian WHERE date(waktu_daftar) = ? AND status = 'menunggu'",
        (today,),
    ).fetchone()["total"]

    total_selesai = conn.execute(
        "SELECT COUNT(*) AS total FROM antrian WHERE date(waktu_daftar) = ? AND status = 'selesai'",
        (today,),
    ).fetchone()["total"]

    total_batal = conn.execute(
        "SELECT COUNT(*) AS total FROM antrian WHERE date(waktu_daftar) = ? AND status = 'batal'",
        (today,),
    ).fetchone()["total"]

    # Rata-rata waktu tunggu (menit) untuk antrian yang sudah dipanggil hari ini
    rows = conn.execute(
        """SELECT waktu_daftar, waktu_dipanggil FROM antrian
           WHERE date(waktu_daftar) = ? AND waktu_dipanggil IS NOT NULL""",
        (today,),
    ).fetchall()

    if rows:
        total_menit = 0
        for r in rows:
            t1 = datetime.fromisoformat(r["waktu_daftar"])
            t2 = datetime.fromisoformat(r["waktu_dipanggil"])
            total_menit += (t2 - t1).total_seconds() / 60
        rata_rata_tunggu = round(total_menit / len(rows), 1)
    else:
        rata_rata_tunggu = 0

    antrian_terbaru = conn.execute(
        """SELECT antrian.*, pasien.nama
           FROM antrian JOIN pasien ON antrian.id_pasien = pasien.id_pasien
           ORDER BY antrian.id_antrian DESC LIMIT 5"""
    ).fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        total_hari_ini=total_hari_ini,
        total_menunggu=total_menunggu,
        total_selesai=total_selesai,
        total_batal=total_batal,
        rata_rata_tunggu=rata_rata_tunggu,
        antrian_terbaru=antrian_terbaru,
    )


# ---------------------------------------------------------------------------
# CRUD Pasien
# ---------------------------------------------------------------------------
@app.route("/pasien")
@login_required
def pasien_list():
    conn = get_db()
    keyword = request.args.get("q", "").strip()

    if keyword:
        data = conn.execute(
            """SELECT * FROM pasien WHERE nama LIKE ? OR nim_nip LIKE ?
               ORDER BY id_pasien DESC""",
            (f"%{keyword}%", f"%{keyword}%"),
        ).fetchall()
    else:
        data = conn.execute("SELECT * FROM pasien ORDER BY id_pasien DESC").fetchall()

    conn.close()
    return render_template("pasien/list.html", data=data, keyword=keyword)


@app.route("/pasien/tambah", methods=["GET", "POST"])
@login_required
def pasien_tambah():
    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        nim_nip = request.form.get("nim_nip", "").strip()
        jenis_kelamin = request.form.get("jenis_kelamin", "").strip()
        no_hp = request.form.get("no_hp", "").strip()

        if not nama:
            flash("Nama wajib diisi.", "danger")
            return redirect(url_for("pasien_tambah"))
        if no_hp and not no_hp.isdigit():
            flash("Nomor HP hanya boleh berisi angka.", "danger")
            return redirect(url_for("pasien_tambah"))

        conn = get_db()
        conn.execute(
            "INSERT INTO pasien (nim_nip, nama, jenis_kelamin, no_hp) VALUES (?, ?, ?, ?)",
            (nim_nip, nama, jenis_kelamin, no_hp),
        )
        conn.commit()
        conn.close()

        flash("Data pasien berhasil ditambahkan.", "success")
        return redirect(url_for("pasien_list"))

    return render_template("pasien/form.html", pasien=None)


@app.route("/pasien/edit/<int:id_pasien>", methods=["GET", "POST"])
@login_required
def pasien_edit(id_pasien):
    conn = get_db()
    pasien = conn.execute(
        "SELECT * FROM pasien WHERE id_pasien = ?", (id_pasien,)
    ).fetchone()

    if pasien is None:
        conn.close()
        flash("Data pasien tidak ditemukan.", "danger")
        return redirect(url_for("pasien_list"))

    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        nim_nip = request.form.get("nim_nip", "").strip()
        jenis_kelamin = request.form.get("jenis_kelamin", "").strip()
        no_hp = request.form.get("no_hp", "").strip()

        if not nama:
            flash("Nama wajib diisi.", "danger")
            conn.close()
            return redirect(url_for("pasien_edit", id_pasien=id_pasien))
        if no_hp and not no_hp.isdigit():
            flash("Nomor HP hanya boleh berisi angka.", "danger")
            conn.close()
            return redirect(url_for("pasien_edit", id_pasien=id_pasien))

        conn.execute(
            """UPDATE pasien SET nim_nip = ?, nama = ?, jenis_kelamin = ?, no_hp = ?
               WHERE id_pasien = ?""",
            (nim_nip, nama, jenis_kelamin, no_hp, id_pasien),
        )
        conn.commit()
        conn.close()

        flash("Data pasien berhasil diperbarui.", "success")
        return redirect(url_for("pasien_list"))

    conn.close()
    return render_template("pasien/form.html", pasien=pasien)


@app.route("/pasien/hapus/<int:id_pasien>", methods=["POST"])
@login_required
def pasien_hapus(id_pasien):
    conn = get_db()
    conn.execute("DELETE FROM pasien WHERE id_pasien = ?", (id_pasien,))
    conn.commit()
    conn.close()

    flash("Data pasien berhasil dihapus.", "success")
    return redirect(url_for("pasien_list"))


# ---------------------------------------------------------------------------
# Manajemen Antrian
# ---------------------------------------------------------------------------
@app.route("/antrian")
@login_required
def antrian_list():
    conn = get_db()
    status_filter = request.args.get("status", "").strip()

    query = """SELECT antrian.*, pasien.nama, pasien.nim_nip
               FROM antrian JOIN pasien ON antrian.id_pasien = pasien.id_pasien"""
    params = ()
    if status_filter:
        query += " WHERE antrian.status = ?"
        params = (status_filter,)
    query += " ORDER BY antrian.id_antrian DESC"

    data = conn.execute(query, params).fetchall()
    conn.close()

    return render_template(
        "antrian/list.html", data=data, status_list=STATUS_LIST, status_filter=status_filter
    )


@app.route("/antrian/tambah", methods=["GET", "POST"])
@login_required
def antrian_tambah():
    conn = get_db()

    if request.method == "POST":
        id_pasien = request.form.get("id_pasien", "").strip()
        keluhan = request.form.get("keluhan", "").strip()
        jenis_layanan = request.form.get("jenis_layanan", "").strip()

        if not id_pasien or not jenis_layanan:
            flash("Pasien dan jenis layanan wajib dipilih.", "danger")
            conn.close()
            return redirect(url_for("antrian_tambah"))

        nomor_antrian = generate_nomor_antrian(conn)
        conn.execute(
            """INSERT INTO antrian (id_pasien, nomor_antrian, keluhan, jenis_layanan, status)
               VALUES (?, ?, ?, ?, 'menunggu')""",
            (id_pasien, nomor_antrian, keluhan, jenis_layanan),
        )
        conn.commit()
        conn.close()

        flash(f"Antrian baru berhasil dibuat: {nomor_antrian}", "success")
        return redirect(url_for("antrian_list"))

    daftar_pasien = conn.execute("SELECT * FROM pasien ORDER BY nama ASC").fetchall()
    conn.close()
    return render_template(
        "antrian/form.html", daftar_pasien=daftar_pasien, jenis_layanan_list=JENIS_LAYANAN
    )


@app.route("/antrian/status/<int:id_antrian>", methods=["POST"])
@login_required
def antrian_ubah_status(id_antrian):
    status_baru = request.form.get("status", "").strip()

    if status_baru not in STATUS_LIST:
        flash("Status tidak valid.", "danger")
        return redirect(url_for("antrian_list"))

    conn = get_db()
    if status_baru == "dipanggil":
        conn.execute(
            "UPDATE antrian SET status = ?, waktu_dipanggil = ? WHERE id_antrian = ?",
            (status_baru, datetime.now().isoformat(sep=" ", timespec="seconds"), id_antrian),
        )
    elif status_baru == "selesai":
        conn.execute(
            "UPDATE antrian SET status = ?, waktu_selesai = ? WHERE id_antrian = ?",
            (status_baru, datetime.now().isoformat(sep=" ", timespec="seconds"), id_antrian),
        )
    else:
        conn.execute(
            "UPDATE antrian SET status = ? WHERE id_antrian = ?", (status_baru, id_antrian)
        )
    conn.commit()
    conn.close()

    flash("Status antrian berhasil diperbarui.", "success")
    return redirect(url_for("antrian_list"))


@app.route("/antrian/hapus/<int:id_antrian>", methods=["POST"])
@login_required
def antrian_hapus(id_antrian):
    conn = get_db()
    conn.execute("DELETE FROM antrian WHERE id_antrian = ?", (id_antrian,))
    conn.commit()
    conn.close()

    flash("Data antrian berhasil dihapus.", "success")
    return redirect(url_for("antrian_list"))


# ---------------------------------------------------------------------------
# Laporan / Statistik
# ---------------------------------------------------------------------------
@app.route("/laporan")
@login_required
def laporan():
    conn = get_db()

    # Grafik jumlah kunjungan 7 hari terakhir
    rows_harian = conn.execute(
        """SELECT date(waktu_daftar) AS tanggal, COUNT(*) AS total
           FROM antrian
           WHERE date(waktu_daftar) >= date('now', '-6 days')
           GROUP BY date(waktu_daftar)
           ORDER BY tanggal ASC"""
    ).fetchall()

    # Grafik jumlah antrian per jenis layanan (semua waktu)
    rows_layanan = conn.execute(
        """SELECT jenis_layanan, COUNT(*) AS total
           FROM antrian
           GROUP BY jenis_layanan
           ORDER BY total DESC"""
    ).fetchall()

    conn.close()

    label_harian = [r["tanggal"] for r in rows_harian]
    data_harian = [r["total"] for r in rows_harian]

    label_layanan = [r["jenis_layanan"] for r in rows_layanan]
    data_layanan = [r["total"] for r in rows_layanan]

    return render_template(
        "laporan.html",
        label_harian=label_harian,
        data_harian=data_harian,
        label_layanan=label_layanan,
        data_layanan=data_layanan,
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
