"""
SISTEM REKORDING TERPADU SAPI PERAH
Berbasis Aplikasi Smartphone - Poktan Wonosari, Desa Burno, Kecamatan Senduro

Aplikasi ini dibangun dengan Streamlit dan SQLite, mengikuti skema:
1. Input data di lapangan (Produksi Susu, Kesehatan, Reproduksi, Pakan, Penjualan)
2. Data tersimpan di database (lokal/cloud)
3. Rekap & Analisis (laporan otomatis & grafik)
4. Keputusan Manajemen
"""

import streamlit as st
import pandas as pd
import sqlite3
import os
from datetime import datetime, date, timedelta
import plotly.express as px
import plotly.graph_objects as go

# ------------------------------------------------------------------
# KONFIGURASI HALAMAN
# ------------------------------------------------------------------
st.set_page_config(
    page_title="Sistem Rekording Sapi Perah",
    page_icon="🐄",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sapi_perah.db")


# ------------------------------------------------------------------
# DATABASE HELPER
# ------------------------------------------------------------------
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS sapi (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kode TEXT UNIQUE NOT NULL,
        nama TEXT,
        laktasi INTEGER DEFAULT 0,
        tanggal_lahir TEXT,
        status TEXT DEFAULT 'Aktif'
    )""")

    c.execute("""
    CREATE TABLE IF NOT EXISTS produksi_susu (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sapi_id INTEGER NOT NULL,
        tanggal TEXT NOT NULL,
        produksi REAL NOT NULL,
        catatan TEXT,
        FOREIGN KEY (sapi_id) REFERENCES sapi(id)
    )""")

    c.execute("""
    CREATE TABLE IF NOT EXISTS kesehatan (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sapi_id INTEGER NOT NULL,
        tanggal TEXT NOT NULL,
        kondisi TEXT,
        catatan TEXT,
        tindakan TEXT,
        FOREIGN KEY (sapi_id) REFERENCES sapi(id)
    )""")

    c.execute("""
    CREATE TABLE IF NOT EXISTS reproduksi (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sapi_id INTEGER NOT NULL,
        tanggal TEXT NOT NULL,
        jenis TEXT,
        keterangan TEXT,
        status TEXT,
        FOREIGN KEY (sapi_id) REFERENCES sapi(id)
    )""")

    c.execute("""
    CREATE TABLE IF NOT EXISTS pakan (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tanggal TEXT NOT NULL,
        jenis_pakan TEXT,
        jumlah_kg REAL,
        biaya REAL,
        keterangan TEXT
    )""")

    c.execute("""
    CREATE TABLE IF NOT EXISTS penjualan (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tanggal TEXT NOT NULL,
        jumlah_liter REAL,
        harga_per_liter REAL,
        total REAL,
        pembeli TEXT
    )""")

    conn.commit()
    conn.close()


def seed_data():
    """Mengisi data contoh agar dashboard tidak kosong saat pertama dijalankan."""
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM sapi")
    if c.fetchone()[0] > 0:
        conn.close()
        return

    sapi_awal = [
        ("S001", "Sapi 001", 2, "2022-03-10", "Aktif"),
        ("S002", "Sapi 002", 1, "2023-01-15", "Aktif"),
        ("S003", "Sapi 003", 2, "2021-11-20", "Aktif"),
        ("S004", "Sapi 004", 1, "2023-05-02", "Aktif"),
    ]
    c.executemany(
        "INSERT INTO sapi (kode, nama, laktasi, tanggal_lahir, status) VALUES (?,?,?,?,?)",
        sapi_awal,
    )
    conn.commit()

    # Ambil ID sapi
    c.execute("SELECT id, kode FROM sapi")
    sapi_ids = {kode: sid for sid, kode in c.fetchall()}

    # Riwayat produksi 7 hari + variasi per sapi (sesuai contoh: 15.0,13.2,12.1,12.5,11.5,12.5,12.5)
    base_prod = {
        "S001": [15.0, 13.2, 12.1, 12.5, 11.5, 12.5, 12.5],
        "S002": [11.0, 10.5, 10.8, 10.2, 10.9, 10.6, 10.8],
        "S003": [13.5, 13.0, 13.4, 12.8, 13.1, 13.0, 13.2],
        "S004": [9.8, 9.5, 9.7, 9.6, 9.4, 9.9, 9.6],
    }
    today = date(2025, 5, 10)
    rows_prod = []
    for kode, values in base_prod.items():
        for i, v in enumerate(values):
            d = today - timedelta(days=(6 - i))
            rows_prod.append((sapi_ids[kode], d.isoformat(), v, ""))
    c.executemany(
        "INSERT INTO produksi_susu (sapi_id, tanggal, produksi, catatan) VALUES (?,?,?,?)",
        rows_prod,
    )

    # Data kesehatan contoh untuk S001
    kesehatan_awal = [
        (sapi_ids["S001"], "2025-05-02", "Sehat", "Tidak ada gejala", "Vitamin"),
        (sapi_ids["S001"], "2025-05-08", "Sehat", "Tidak ada gejala", "Vaksin PMK"),
    ]
    c.executemany(
        "INSERT INTO kesehatan (sapi_id, tanggal, kondisi, catatan, tindakan) VALUES (?,?,?,?,?)",
        kesehatan_awal,
    )

    # Data reproduksi contoh untuk S001
    reproduksi_awal = [
        (sapi_ids["S001"], "2025-05-01", "Birahi", "Birahi terdeteksi", "Diamati"),
        (sapi_ids["S001"], "2025-05-02", "Inseminasi (IB)", "IB dilakukan oleh inseminator", "Dalam IB"),
    ]
    c.executemany(
        "INSERT INTO reproduksi (sapi_id, tanggal, jenis, keterangan, status) VALUES (?,?,?,?,?)",
        reproduksi_awal,
    )

    # Data pakan contoh
    pakan_awal = [
        ("2025-05-08", "Rumput Gajah", 200, 0, "Pakan hijauan harian"),
        ("2025-05-08", "Konsentrat", 50, 250000, "Pakan tambahan"),
        ("2025-05-09", "Rumput Gajah", 200, 0, "Pakan hijauan harian"),
    ]
    c.executemany(
        "INSERT INTO pakan (tanggal, jenis_pakan, jumlah_kg, biaya, keterangan) VALUES (?,?,?,?,?)",
        pakan_awal,
    )

    # Data penjualan contoh
    penjualan_awal = [
        ("2025-05-08", 50, 8000, 400000, "Koperasi Susu Wonosari"),
        ("2025-05-09", 48, 8000, 384000, "Koperasi Susu Wonosari"),
    ]
    c.executemany(
        "INSERT INTO penjualan (tanggal, jumlah_liter, harga_per_liter, total, pembeli) VALUES (?,?,?,?,?)",
        penjualan_awal,
    )

    conn.commit()
    conn.close()


def fetch_df(query, params=()):
    conn = get_conn()
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df


def run_action(query, params=()):
    conn = get_conn()
    c = conn.cursor()
    c.execute(query, params)
    conn.commit()
    conn.close()


def get_sapi_list():
    return fetch_df("SELECT id, kode, nama, laktasi, status FROM sapi ORDER BY kode")


def sapi_label_map():
    df = get_sapi_list()
    return {row["id"]: f"{row['kode']} - {row['nama']} (Laktasi {row['laktasi']})" for _, row in df.iterrows()}


# ------------------------------------------------------------------
# INISIALISASI
# ------------------------------------------------------------------
init_db()
seed_data()


# ------------------------------------------------------------------
# SIDEBAR / NAVIGASI
# ------------------------------------------------------------------
st.sidebar.markdown("## 🐄 Sistem Rekording Sapi Perah")
st.sidebar.caption("Poktan Wonosari • Desa Burno • Kecamatan Senduro")

menu = st.sidebar.radio(
    "Navigasi",
    [
        "🏠 Beranda",
        "🐮 Data Sapi",
        "🥛 Produksi Susu",
        "➕ Kesehatan Ternak",
        "♻️ Reproduksi",
        "🌾 Pakan",
        "💰 Penjualan Susu",
        "📊 Rekap & Laporan",
    ],
)

st.sidebar.markdown("---")
st.sidebar.info(
    "Catat data harian ternak melalui aplikasi ini. "
    "Data otomatis tersimpan dan diolah menjadi informasi produksi, "
    "kesehatan, reproduksi, pakan, serta keuangan untuk mendukung "
    "keputusan manajemen."
)


# ------------------------------------------------------------------
# HALAMAN: BERANDA / DASHBOARD
# ------------------------------------------------------------------
def halaman_beranda():
    st.title("🐄 Sistem Rekording Terpadu Sapi Perah")
    st.subheader("Berbasis Aplikasi Smartphone")
    st.caption("Poktan Wonosari, Desa Burno, Kecamatan Senduro")
    st.markdown("---")

    # Tentukan rentang "bulan ini" berdasarkan data produksi terakhir
    df_prod = fetch_df("SELECT * FROM produksi_susu")
    df_sapi = get_sapi_list()

    if df_prod.empty:
        st.warning("Belum ada data produksi susu. Silakan tambahkan data melalui menu **Produksi Susu**.")
        return

    df_prod["tanggal"] = pd.to_datetime(df_prod["tanggal"])
    ref_date = df_prod["tanggal"].max()
    bulan_ini = df_prod[(df_prod["tanggal"].dt.year == ref_date.year) & (df_prod["tanggal"].dt.month == ref_date.month)]

    total_produksi = bulan_ini["produksi"].sum()
    jumlah_hari = bulan_ini["tanggal"].dt.date.nunique()
    jumlah_sapi_aktif = len(df_sapi[df_sapi["status"] == "Aktif"]) if not df_sapi.empty else 0
    rata2_per_ekor_hari = (total_produksi / jumlah_sapi_aktif / jumlah_hari) if (jumlah_sapi_aktif and jumlah_hari) else 0

    # Sapi sakit (kondisi terakhir = Sakit)
    df_kes = fetch_df("SELECT * FROM kesehatan")
    sapi_sakit = 0
    if not df_kes.empty:
        df_kes["tanggal"] = pd.to_datetime(df_kes["tanggal"])
        latest_kes = df_kes.sort_values("tanggal").groupby("sapi_id").tail(1)
        sapi_sakit = (latest_kes["kondisi"] == "Sakit").sum()

    # IB Berhasil bulan ini (status reproduksi = Bunting / Berhasil)
    df_repro = fetch_df("SELECT * FROM reproduksi")
    ib_berhasil = 0
    if not df_repro.empty:
        df_repro["tanggal"] = pd.to_datetime(df_repro["tanggal"])
        repro_bulan = df_repro[(df_repro["tanggal"].dt.year == ref_date.year) & (df_repro["tanggal"].dt.month == ref_date.month)]
        ib_berhasil = repro_bulan["status"].isin(["Bunting", "Berhasil"]).sum()

    st.markdown(f"#### Ringkasan Bulan Ini ({ref_date.strftime('%B %Y')})")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Produksi", f"{total_produksi:,.1f} L")
    col2.metric("Rata-rata / ekor / hari", f"{rata2_per_ekor_hari:,.1f} L")
    col3.metric("Sapi Sakit", f"{int(sapi_sakit)} ekor")
    col4.metric("IB Berhasil", f"{int(ib_berhasil)} ekor")

    st.markdown("#### Grafik Produksi Bulanan")
    df_prod["bulan"] = df_prod["tanggal"].dt.to_period("M").astype(str)
    grafik = df_prod.groupby("bulan")["produksi"].sum().reset_index()
    fig = px.line(grafik, x="bulan", y="produksi", markers=True,
                   labels={"bulan": "Bulan", "produksi": "Total Produksi (Liter)"})
    fig.update_traces(line_color="#1f77b4")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Daftar Sapi & Produksi Terakhir")
    if df_sapi.empty:
        st.info("Belum ada data sapi.")
    else:
        latest_prod = df_prod.sort_values("tanggal").groupby("sapi_id").tail(1)[["sapi_id", "tanggal", "produksi"]]
        merged = df_sapi.merge(latest_prod, left_on="id", right_on="sapi_id", how="left")
        merged = merged[["kode", "nama", "laktasi", "status", "tanggal", "produksi"]]
        merged.columns = ["Kode", "Nama", "Laktasi", "Status", "Tgl Produksi Terakhir", "Produksi (L)"]
        st.dataframe(merged, use_container_width=True, hide_index=True)


# ------------------------------------------------------------------
# HALAMAN: DATA SAPI (IDENTITAS SAPI)
# ------------------------------------------------------------------
def halaman_data_sapi():
    st.title("🐮 Identitas Sapi")
    st.caption("Kelola data identitas setiap ekor sapi perah.")

    with st.expander("➕ Tambah Sapi Baru", expanded=False):
        with st.form("form_tambah_sapi", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            kode = c1.text_input("Kode Sapi (contoh: S005)")
            nama = c2.text_input("Nama Sapi")
            laktasi = c3.number_input("Laktasi ke-", min_value=0, step=1, value=1)
            c4, c5 = st.columns(2)
            tgl_lahir = c4.date_input("Tanggal Lahir", value=date(2022, 1, 1))
            status = c5.selectbox("Status", ["Aktif", "Dijual", "Mati", "Kering"])
            submitted = st.form_submit_button("Simpan Data Sapi")

            if submitted:
                if not kode:
                    st.error("Kode sapi wajib diisi.")
                else:
                    try:
                        run_action(
                            "INSERT INTO sapi (kode, nama, laktasi, tanggal_lahir, status) VALUES (?,?,?,?,?)",
                            (kode.strip().upper(), nama, int(laktasi), tgl_lahir.isoformat(), status),
                        )
                        st.success(f"Sapi {kode} berhasil ditambahkan.")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("Kode sapi sudah terdaftar. Gunakan kode lain.")

    st.markdown("#### Daftar Sapi")
    df = get_sapi_list()
    if df.empty:
        st.info("Belum ada data sapi.")
        return

    cari = st.text_input("🔍 Cari sapi (kode atau nama)")
    if cari:
        df = df[df["kode"].str.contains(cari, case=False) | df["nama"].str.contains(cari, case=False)]

    st.dataframe(
        df.rename(columns={"kode": "Kode", "nama": "Nama", "laktasi": "Laktasi", "status": "Status"})[
            ["Kode", "Nama", "Laktasi", "Status"]
        ],
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("#### Ubah / Hapus Data Sapi")
    label_map = sapi_label_map()
    if label_map:
        pilihan = st.selectbox("Pilih sapi", options=list(label_map.keys()), format_func=lambda x: label_map[x])
        data_sapi = fetch_df("SELECT * FROM sapi WHERE id = ?", (pilihan,)).iloc[0]

        with st.form("form_edit_sapi"):
            c1, c2, c3 = st.columns(3)
            nama_baru = c1.text_input("Nama Sapi", value=data_sapi["nama"])
            laktasi_baru = c2.number_input("Laktasi ke-", min_value=0, step=1, value=int(data_sapi["laktasi"]))
            status_baru = c3.selectbox("Status", ["Aktif", "Dijual", "Mati", "Kering"],
                                        index=["Aktif", "Dijual", "Mati", "Kering"].index(data_sapi["status"]) if data_sapi["status"] in ["Aktif", "Dijual", "Mati", "Kering"] else 0)
            colb1, colb2 = st.columns(2)
            simpan = colb1.form_submit_button("💾 Simpan Perubahan")
            hapus = colb2.form_submit_button("🗑️ Hapus Sapi")

            if simpan:
                run_action(
                    "UPDATE sapi SET nama=?, laktasi=?, status=? WHERE id=?",
                    (nama_baru, int(laktasi_baru), status_baru, int(pilihan)),
                )
                st.success("Data sapi berhasil diperbarui.")
                st.rerun()

            if hapus:
                run_action("DELETE FROM sapi WHERE id=?", (int(pilihan),))
                st.warning("Data sapi dihapus.")
                st.rerun()


# ------------------------------------------------------------------
# HALAMAN: PRODUKSI SUSU
# ------------------------------------------------------------------
def halaman_produksi_susu():
    st.title("🥛 Produksi Susu")
    st.caption("Pencatatan produksi susu harian per ekor.")

    label_map = sapi_label_map()
    if not label_map:
        st.warning("Tambahkan data sapi terlebih dahulu di menu **Data Sapi**.")
        return

    sapi_id = st.selectbox("Pilih Sapi", options=list(label_map.keys()), format_func=lambda x: label_map[x])

    with st.form("form_produksi", clear_on_submit=True):
        c1, c2 = st.columns(2)
        tanggal = c1.date_input("Tanggal", value=date.today())
        produksi = c2.number_input("Produksi Hari Ini (Liter)", min_value=0.0, step=0.1, format="%.1f")
        catatan = st.text_area("Catatan (opsional)")
        submitted = st.form_submit_button("➕ Tambah Data")

        if submitted:
            run_action(
                "INSERT INTO produksi_susu (sapi_id, tanggal, produksi, catatan) VALUES (?,?,?,?)",
                (int(sapi_id), tanggal.isoformat(), float(produksi), catatan),
            )
            st.success("Data produksi berhasil disimpan.")
            st.rerun()

    st.markdown("---")
    df = fetch_df("SELECT tanggal, produksi, catatan FROM produksi_susu WHERE sapi_id=? ORDER BY tanggal", (int(sapi_id),))
    if df.empty:
        st.info("Belum ada data produksi untuk sapi ini.")
        return

    df["tanggal"] = pd.to_datetime(df["tanggal"])

    terakhir = df.iloc[-1]
    colA, colB = st.columns([1, 2])
    with colA:
        st.metric(f"Produksi Terakhir ({terakhir['tanggal'].strftime('%d-%m-%Y')})", f"{terakhir['produksi']:.1f} Liter")

    with colB:
        st.markdown("**Riwayat Produksi (7 Hari Terakhir)**")
        df7 = df.tail(7).copy()
        df7["label"] = df7["tanggal"].dt.strftime("%d/%m")
        fig = px.bar(df7, x="label", y="produksi", labels={"label": "Tanggal", "produksi": "Liter"})
        fig.update_traces(marker_color="#4d8fcd")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("**Riwayat Lengkap**")
    tampil = df.copy()
    tampil["tanggal"] = tampil["tanggal"].dt.strftime("%d-%m-%Y")
    tampil.columns = ["Tanggal", "Produksi (L)", "Catatan"]
    st.dataframe(tampil.sort_values("Tanggal", ascending=False), use_container_width=True, hide_index=True)


# ------------------------------------------------------------------
# HALAMAN: KESEHATAN TERNAK
# ------------------------------------------------------------------
def halaman_kesehatan():
    st.title("➕ Kesehatan Ternak")
    st.caption("Pencatatan kesehatan, obat, vaksin, dan tindakan.")

    label_map = sapi_label_map()
    if not label_map:
        st.warning("Tambahkan data sapi terlebih dahulu di menu **Data Sapi**.")
        return

    sapi_id = st.selectbox("Pilih Sapi", options=list(label_map.keys()), format_func=lambda x: label_map[x], key="kes_sapi")

    with st.form("form_kesehatan", clear_on_submit=True):
        c1, c2 = st.columns(2)
        tanggal = c1.date_input("Tanggal", value=date.today())
        kondisi = c2.selectbox("Kondisi", ["Sehat", "Sakit", "Pemulihan"])
        catatan = st.text_area("Catatan (gejala / kondisi)")
        tindakan = st.text_input("Tindakan (obat, vaksin, dsb.)")
        submitted = st.form_submit_button("➕ Catat Kesehatan")

        if submitted:
            run_action(
                "INSERT INTO kesehatan (sapi_id, tanggal, kondisi, catatan, tindakan) VALUES (?,?,?,?,?)",
                (int(sapi_id), tanggal.isoformat(), kondisi, catatan, tindakan),
            )
            st.success("Data kesehatan berhasil disimpan.")
            st.rerun()

    st.markdown("---")
    df = fetch_df("SELECT tanggal, kondisi, catatan, tindakan FROM kesehatan WHERE sapi_id=? ORDER BY tanggal DESC", (int(sapi_id),))
    if df.empty:
        st.info("Belum ada riwayat kesehatan untuk sapi ini.")
        return

    terakhir = df.iloc[0]
    c1, c2, c3 = st.columns(3)
    c1.metric("Kondisi Terakhir", terakhir["kondisi"])
    c2.metric("Catatan Terakhir", terakhir["catatan"] or "-")
    c3.metric("Tindakan Terakhir", terakhir["tindakan"] or "-")

    st.markdown("**Riwayat Kesehatan**")
    tampil = df.copy()
    tampil["tanggal"] = pd.to_datetime(tampil["tanggal"]).dt.strftime("%d-%m-%Y")
    tampil.columns = ["Tanggal", "Kondisi", "Catatan", "Tindakan"]
    st.dataframe(tampil, use_container_width=True, hide_index=True)


# ------------------------------------------------------------------
# HALAMAN: REPRODUKSI
# ------------------------------------------------------------------
def halaman_reproduksi():
    st.title("♻️ Reproduksi")
    st.caption("Pencatatan reproduksi: birahi, IB, kebuntingan, dan kelahiran.")

    label_map = sapi_label_map()
    if not label_map:
        st.warning("Tambahkan data sapi terlebih dahulu di menu **Data Sapi**.")
        return

    sapi_id = st.selectbox("Pilih Sapi", options=list(label_map.keys()), format_func=lambda x: label_map[x], key="repro_sapi")

    with st.form("form_reproduksi", clear_on_submit=True):
        c1, c2 = st.columns(2)
        tanggal = c1.date_input("Tanggal", value=date.today())
        jenis = c2.selectbox("Jenis Kegiatan", ["Birahi", "Inseminasi (IB)", "Cek Kebuntingan", "Kelahiran"])
        keterangan = st.text_area("Keterangan")
        status = st.selectbox("Status", ["Diamati", "Dalam IB", "Bunting", "Berhasil", "Gagal", "Melahirkan"])
        submitted = st.form_submit_button("➕ Catat Reproduksi")

        if submitted:
            run_action(
                "INSERT INTO reproduksi (sapi_id, tanggal, jenis, keterangan, status) VALUES (?,?,?,?,?)",
                (int(sapi_id), tanggal.isoformat(), jenis, keterangan, status),
            )
            st.success("Data reproduksi berhasil disimpan.")
            st.rerun()

    st.markdown("---")
    df = fetch_df("SELECT tanggal, jenis, keterangan, status FROM reproduksi WHERE sapi_id=? ORDER BY tanggal DESC", (int(sapi_id),))
    if df.empty:
        st.info("Belum ada riwayat reproduksi untuk sapi ini.")
        return

    # Ringkasan seperti pada gambar referensi
    birahi_terakhir = df[df["jenis"] == "Birahi"]["tanggal"].max()
    ib_terakhir = df[df["jenis"] == "Inseminasi (IB)"]["tanggal"].max()
    status_terakhir = df.iloc[0]["status"]

    c1, c2, c3 = st.columns(3)
    c1.metric("Birahi Terakhir", birahi_terakhir if pd.notna(birahi_terakhir) else "-")
    c2.metric("IB (Inseminasi) Terakhir", ib_terakhir if pd.notna(ib_terakhir) else "-")
    c3.metric("Status Saat Ini", status_terakhir)

    if pd.notna(ib_terakhir):
        perkiraan_bunting = pd.to_datetime(ib_terakhir) + timedelta(days=283)
        st.info(f"📅 Perkiraan tanggal kelahiran (jika IB berhasil): **{perkiraan_bunting.strftime('%d-%m-%Y')}** (± 283 hari setelah IB)")

    st.markdown("**Riwayat Reproduksi**")
    tampil = df.copy()
    tampil["tanggal"] = pd.to_datetime(tampil["tanggal"]).dt.strftime("%d-%m-%Y")
    tampil.columns = ["Tanggal", "Jenis", "Keterangan", "Status"]
    st.dataframe(tampil, use_container_width=True, hide_index=True)


# ------------------------------------------------------------------
# HALAMAN: PAKAN
# ------------------------------------------------------------------
def halaman_pakan():
    st.title("🌾 Pakan")
    st.caption("Pencatatan pemberian pakan harian untuk seluruh ternak.")

    with st.form("form_pakan", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        tanggal = c1.date_input("Tanggal", value=date.today())
        jenis_pakan = c2.selectbox("Jenis Pakan", ["Rumput Gajah", "Jerami", "Konsentrat", "Ampas Tahu", "Mineral", "Lainnya"])
        jumlah = c3.number_input("Jumlah (kg)", min_value=0.0, step=1.0)
        c4, c5 = st.columns(2)
        biaya = c4.number_input("Biaya (Rp)", min_value=0.0, step=1000.0)
        keterangan = c5.text_input("Keterangan")
        submitted = st.form_submit_button("➕ Catat Pakan")

        if submitted:
            run_action(
                "INSERT INTO pakan (tanggal, jenis_pakan, jumlah_kg, biaya, keterangan) VALUES (?,?,?,?,?)",
                (tanggal.isoformat(), jenis_pakan, float(jumlah), float(biaya), keterangan),
            )
            st.success("Data pakan berhasil disimpan.")
            st.rerun()

    st.markdown("---")
    df = fetch_df("SELECT * FROM pakan ORDER BY tanggal DESC")
    if df.empty:
        st.info("Belum ada data pakan.")
        return

    df["tanggal"] = pd.to_datetime(df["tanggal"])

    bulan_ini = df[(df["tanggal"].dt.month == df["tanggal"].max().month) & (df["tanggal"].dt.year == df["tanggal"].max().year)]
    c1, c2 = st.columns(2)
    c1.metric("Total Pakan Bulan Ini (kg)", f"{bulan_ini['jumlah_kg'].sum():,.0f} kg")
    c2.metric("Total Biaya Pakan Bulan Ini", f"Rp {bulan_ini['biaya'].sum():,.0f}")

    st.markdown("**Rekap per Jenis Pakan**")
    rekap = df.groupby("jenis_pakan").agg(Total_kg=("jumlah_kg", "sum"), Total_Biaya=("biaya", "sum")).reset_index()
    fig = px.bar(rekap, x="jenis_pakan", y="Total_kg", labels={"jenis_pakan": "Jenis Pakan", "Total_kg": "Total (kg)"})
    fig.update_traces(marker_color="#7d5fcb")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("**Riwayat Pakan**")
    tampil = df.copy()
    tampil["tanggal"] = tampil["tanggal"].dt.strftime("%d-%m-%Y")
    tampil = tampil[["tanggal", "jenis_pakan", "jumlah_kg", "biaya", "keterangan"]]
    tampil.columns = ["Tanggal", "Jenis Pakan", "Jumlah (kg)", "Biaya (Rp)", "Keterangan"]
    st.dataframe(tampil, use_container_width=True, hide_index=True)


# ------------------------------------------------------------------
# HALAMAN: PENJUALAN SUSU
# ------------------------------------------------------------------
def halaman_penjualan():
    st.title("💰 Penjualan Susu")
    st.caption("Pencatatan penjualan susu dan pendapatan.")

    with st.form("form_penjualan", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        tanggal = c1.date_input("Tanggal", value=date.today())
        jumlah_liter = c2.number_input("Jumlah Terjual (Liter)", min_value=0.0, step=0.5)
        harga = c3.number_input("Harga per Liter (Rp)", min_value=0.0, step=500.0, value=8000.0)
        pembeli = st.text_input("Pembeli / Koperasi", value="Koperasi Susu Wonosari")
        submitted = st.form_submit_button("➕ Catat Penjualan")

        if submitted:
            total = float(jumlah_liter) * float(harga)
            run_action(
                "INSERT INTO penjualan (tanggal, jumlah_liter, harga_per_liter, total, pembeli) VALUES (?,?,?,?,?)",
                (tanggal.isoformat(), float(jumlah_liter), float(harga), total, pembeli),
            )
            st.success(f"Penjualan berhasil disimpan. Total: Rp {total:,.0f}")
            st.rerun()

    st.markdown("---")
    df = fetch_df("SELECT * FROM penjualan ORDER BY tanggal DESC")
    if df.empty:
        st.info("Belum ada data penjualan.")
        return

    df["tanggal"] = pd.to_datetime(df["tanggal"])
    bulan_ini = df[(df["tanggal"].dt.month == df["tanggal"].max().month) & (df["tanggal"].dt.year == df["tanggal"].max().year)]

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Terjual Bulan Ini", f"{bulan_ini['jumlah_liter'].sum():,.1f} L")
    c2.metric("Total Pendapatan Bulan Ini", f"Rp {bulan_ini['total'].sum():,.0f}")
    rata2_harga = bulan_ini["total"].sum() / bulan_ini["jumlah_liter"].sum() if bulan_ini["jumlah_liter"].sum() else 0
    c3.metric("Rata-rata Harga / Liter", f"Rp {rata2_harga:,.0f}")

    st.markdown("**Tren Pendapatan**")
    grafik = df.groupby(df["tanggal"].dt.date)["total"].sum().reset_index()
    grafik.columns = ["Tanggal", "Total"]
    fig = px.line(grafik, x="Tanggal", y="Total", markers=True, labels={"Total": "Pendapatan (Rp)"})
    fig.update_traces(line_color="#f5a623")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("**Riwayat Penjualan**")
    tampil = df.copy()
    tampil["tanggal"] = tampil["tanggal"].dt.strftime("%d-%m-%Y")
    tampil = tampil[["tanggal", "jumlah_liter", "harga_per_liter", "total", "pembeli"]]
    tampil.columns = ["Tanggal", "Jumlah (L)", "Harga/L (Rp)", "Total (Rp)", "Pembeli"]
    st.dataframe(tampil, use_container_width=True, hide_index=True)


# ------------------------------------------------------------------
# HALAMAN: REKAP & LAPORAN
# ------------------------------------------------------------------
def halaman_rekap():
    st.title("📊 Rekap & Laporan")
    st.caption("Rekap data otomatis dan laporan kinerja usaha sapi perah.")

    df_prod = fetch_df("SELECT p.*, s.kode, s.nama, s.laktasi FROM produksi_susu p JOIN sapi s ON p.sapi_id = s.id")
    if df_prod.empty:
        st.info("Belum ada data untuk direkap.")
        return

    df_prod["tanggal"] = pd.to_datetime(df_prod["tanggal"])
    min_date, max_date = df_prod["tanggal"].min().date(), df_prod["tanggal"].max().date()

    c1, c2 = st.columns(2)
    start = c1.date_input("Dari Tanggal", value=min_date, min_value=min_date, max_value=max_date)
    end = c2.date_input("Sampai Tanggal", value=max_date, min_value=min_date, max_value=max_date)

    mask = (df_prod["tanggal"].dt.date >= start) & (df_prod["tanggal"].dt.date <= end)
    df_filtered = df_prod[mask]

    if df_filtered.empty:
        st.warning("Tidak ada data pada rentang tanggal ini.")
        return

    jumlah_hari = df_filtered["tanggal"].dt.date.nunique()
    jumlah_sapi = df_filtered["sapi_id"].nunique()
    total_produksi = df_filtered["produksi"].sum()
    rata2 = total_produksi / jumlah_sapi / jumlah_hari if jumlah_sapi and jumlah_hari else 0

    # Sapi sakit & IB berhasil pada rentang waktu
    df_kes = fetch_df("SELECT * FROM kesehatan")
    sapi_sakit = 0
    if not df_kes.empty:
        df_kes["tanggal"] = pd.to_datetime(df_kes["tanggal"])
        kes_filtered = df_kes[(df_kes["tanggal"].dt.date >= start) & (df_kes["tanggal"].dt.date <= end)]
        sapi_sakit = (kes_filtered["kondisi"] == "Sakit").sum()

    df_repro = fetch_df("SELECT * FROM reproduksi")
    ib_berhasil = 0
    if not df_repro.empty:
        df_repro["tanggal"] = pd.to_datetime(df_repro["tanggal"])
        repro_filtered = df_repro[(df_repro["tanggal"].dt.date >= start) & (df_repro["tanggal"].dt.date <= end)]
        ib_berhasil = repro_filtered["status"].isin(["Bunting", "Berhasil"]).sum()

    st.markdown(f"#### Ringkasan {start.strftime('%d-%m-%Y')} s.d. {end.strftime('%d-%m-%Y')}")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Produksi", f"{total_produksi:,.1f} L")
    col2.metric("Rata-rata / ekor / hari", f"{rata2:,.1f} L")
    col3.metric("Sapi Sakit", f"{int(sapi_sakit)} ekor")
    col4.metric("IB Berhasil", f"{int(ib_berhasil)} ekor")

    st.markdown("---")
    tab1, tab2, tab3 = st.tabs(["📈 Grafik Produksi", "🐮 Produksi per Sapi", "💵 Keuangan"])

    with tab1:
        harian = df_filtered.groupby(df_filtered["tanggal"].dt.date)["produksi"].sum().reset_index()
        harian.columns = ["Tanggal", "Produksi"]
        fig = px.line(harian, x="Tanggal", y="Produksi", markers=True, labels={"Produksi": "Total Produksi (Liter)"})
        fig.update_traces(line_color="#1f77b4")
        st.plotly_chart(fig, use_container_width=True)

        bulanan = df_filtered.copy()
        bulanan["bulan"] = bulanan["tanggal"].dt.to_period("M").astype(str)
        bulanan = bulanan.groupby("bulan")["produksi"].sum().reset_index()
        fig2 = px.bar(bulanan, x="bulan", y="produksi", labels={"bulan": "Bulan", "produksi": "Total Produksi (Liter)"})
        fig2.update_traces(marker_color="#2ca02c")
        st.plotly_chart(fig2, use_container_width=True)

    with tab2:
        per_sapi = df_filtered.groupby(["kode", "nama"])["produksi"].agg(["sum", "mean", "count"]).reset_index()
        per_sapi.columns = ["Kode", "Nama", "Total Produksi (L)", "Rata-rata Harian (L)", "Jumlah Hari Catat"]
        per_sapi["Total Produksi (L)"] = per_sapi["Total Produksi (L)"].round(1)
        per_sapi["Rata-rata Harian (L)"] = per_sapi["Rata-rata Harian (L)"].round(1)
        st.dataframe(per_sapi, use_container_width=True, hide_index=True)

        fig3 = px.pie(per_sapi, names="Kode", values="Total Produksi (L)", title="Kontribusi Produksi per Sapi")
        st.plotly_chart(fig3, use_container_width=True)

    with tab3:
        df_jual = fetch_df("SELECT * FROM penjualan")
        df_pakan = fetch_df("SELECT * FROM pakan")

        pendapatan = 0
        biaya_pakan = 0
        if not df_jual.empty:
            df_jual["tanggal"] = pd.to_datetime(df_jual["tanggal"])
            jual_f = df_jual[(df_jual["tanggal"].dt.date >= start) & (df_jual["tanggal"].dt.date <= end)]
            pendapatan = jual_f["total"].sum()
        if not df_pakan.empty:
            df_pakan["tanggal"] = pd.to_datetime(df_pakan["tanggal"])
            pakan_f = df_pakan[(df_pakan["tanggal"].dt.date >= start) & (df_pakan["tanggal"].dt.date <= end)]
            biaya_pakan = pakan_f["biaya"].sum()

        laba = pendapatan - biaya_pakan
        c1, c2, c3 = st.columns(3)
        c1.metric("Pendapatan Penjualan Susu", f"Rp {pendapatan:,.0f}")
        c2.metric("Biaya Pakan", f"Rp {biaya_pakan:,.0f}")
        c3.metric("Estimasi Laba Kotor", f"Rp {laba:,.0f}")

    st.markdown("---")
    st.markdown("#### Unduh Data")
    csv = df_filtered[["tanggal", "kode", "nama", "laktasi", "produksi", "catatan"]].to_csv(index=False)
    st.download_button("⬇️ Unduh Data Produksi (CSV)", data=csv, file_name="rekap_produksi_susu.csv", mime="text/csv")


# ------------------------------------------------------------------
# ROUTING HALAMAN
# ------------------------------------------------------------------
if menu == "🏠 Beranda":
    halaman_beranda()
elif menu == "🐮 Data Sapi":
    halaman_data_sapi()
elif menu == "🥛 Produksi Susu":
    halaman_produksi_susu()
elif menu == "➕ Kesehatan Ternak":
    halaman_kesehatan()
elif menu == "♻️ Reproduksi":
    halaman_reproduksi()
elif menu == "🌾 Pakan":
    halaman_pakan()
elif menu == "💰 Penjualan Susu":
    halaman_penjualan()
elif menu == "📊 Rekap & Laporan":
    halaman_rekap()

st.markdown("---")
st.caption("Sistem Rekording Terpadu Sapi Perah © 2026 - Poktan Wonosari, Desa Burno, Kecamatan Senduro")
