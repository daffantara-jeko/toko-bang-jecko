"""Lapisan data bersama untuk Web 1 (Kasir) dan Web 2 (Owner).

Dua mode penyimpanan:
- Supabase (dipakai online): isi SUPABASE_URL dan SUPABASE_KEY di Secrets Streamlit.
- Demo lokal (SQLite): otomatis dipakai kalau Secrets belum diisi. Data demo
  TIDAK permanen di Streamlit Cloud, hanya untuk mencoba.
"""
from __future__ import annotations

import os
import sqlite3
import threading
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

WIB = ZoneInfo("Asia/Jakarta")

TABLES = {
    "produk": ["id", "nama", "kategori", "ikon", "harga_min", "harga_max", "harga_modal",
               "stok_awal", "foto", "aktif", "urut"],
    "pelanggan": ["id", "nama", "hp", "alamat", "dibuat"],
    "penjualan": ["id", "no_nota", "waktu", "tanggal", "jam", "jenis", "pelanggan_id",
                  "pelanggan_nama", "pelanggan_hp", "pelanggan_alamat", "total", "hpp",
                  "bayar", "diterima", "kembali", "kasir"],
    "penjualan_item": ["id", "penjualan_id", "tanggal", "produk_id", "nama", "qty", "harga",
                       "modal", "subtotal"],
    "kulakan": ["id", "waktu", "tanggal", "pemasok", "catatan", "total"],
    "kulakan_item": ["id", "kulakan_id", "tanggal", "produk_id", "nama", "qty", "harga", "subtotal"],
    "biaya": ["id", "tanggal", "kategori", "keterangan", "jumlah", "waktu"],
    "pengaturan": ["kunci", "nilai"],
}
INT_COLS = {"harga_min", "harga_max", "harga_modal", "stok_awal", "urut", "total", "hpp",
            "diterima", "kembali", "qty", "harga", "modal", "subtotal", "jumlah"}
BOOL_COLS = {"aktif"}

# Daftar barang awal (dipakai untuk mengisi database demo; versi Supabase ada di schema.sql)
SEED_PRODUK = [
    ("le-galon", "Le Minerale galon", "Le Minerale", "galon", 23000, 26000),
    ("le-600", "Le Minerale 600ml", "Le Minerale", "botol", 47000, 50000),
    ("le-1500", "Le Minerale 1500ml", "Le Minerale", "botol_besar", 55000, 56000),
    ("le-330", "Le Minerale 330ml", "Le Minerale", "botol_kecil", 38000, 39000),
    ("aqua-galon-isi", "Galon Aqua + isi", "Aqua", "galon", 75000, 75000),
    ("aqua-isi-ulang", "Aqua galon isi ulang", "Aqua", "galon", 20500, 22000),
    ("aqua-600", "Aqua 600ml", "Aqua", "botol", 47000, 47000),
    ("aqua-1500", "Aqua 1500ml", "Aqua", "botol_besar", 55000, 56000),
    ("aqua-330", "Aqua 330ml", "Aqua", "botol_kecil", 38000, 39000),
    ("aqua-gelas", "Aqua gelas", "Aqua", "gelas", 38000, 39000),
    ("vit-galon", "VIT galon", "VIT", "galon", 19000, 19000),
    ("vit-550", "VIT 550ml", "VIT", "botol", 34000, 35000),
    ("vit-1500", "VIT 1500ml", "VIT", "botol_besar", 35000, 35000),
    ("vit-330", "VIT 330ml", "VIT", "botol_kecil", 33000, 33000),
    ("vit-gelas", "VIT gelas", "VIT", "gelas", 22500, 24000),
    ("vit-220", "VIT 220ml Moksa", "VIT", "gelas", 20000, 20000),
    ("cleo-isi-ulang", "Cleo galon isi ulang", "Cleo", "galon", 20000, 22000),
    ("cleo-mini", "Cleo mini", "Cleo", "botol_kecil", 19000, 20000),
    ("nestle-galon", "Nestle galon", "Nestle", "galon", 23000, 25000),
    ("gas-melon", "Gas melon (isi)", "Gas", "gas_melon", 19000, 20000),
    ("gas-55", "Gas 5,5 kg", "Gas", "gas_besar", 120000, 120000),
    ("gas-12", "Gas 12 kg", "Gas", "gas_besar", 245000, 245000),
    ("gas-melon-tabung", "Gas melon + tabung", "Gas", "gas_melon", 190000, 190000),
    ("teh-pucuk", "Teh Pucuk", "Lainnya", "teh", 63000, 65000),
]


def now() -> datetime:
    return datetime.now(WIB)


def new_id() -> str:
    return uuid.uuid4().hex[:16]


def _clean(table: str, row: dict) -> dict:
    cols = TABLES[table]
    out = {}
    for k, v in row.items():
        if k not in cols:
            continue
        if k in INT_COLS and v is not None and v != "":
            v = int(round(float(v)))
        if k in BOOL_COLS and v is not None:
            v = bool(v)
        out[k] = v
    return out


def _secret(name: str):
    try:
        return st.secrets.get(name)
    except Exception:
        return os.environ.get(name)


# --------------------------------------------------------------------------- Supabase
class SupabaseStore:
    mode = "supabase"

    def __init__(self, url: str, key: str):
        from supabase import create_client
        self.sb = create_client(url, key)

    def select(self, table, eq=None, gte=None, lte=None, order=None, desc=False):
        rows, start, step = [], 0, 1000
        while True:
            q = self.sb.table(table).select("*")
            for k, v in (eq or {}).items():
                q = q.eq(k, v)
            for k, v in (gte or {}).items():
                q = q.gte(k, v)
            for k, v in (lte or {}).items():
                q = q.lte(k, v)
            if order:
                q = q.order(order, desc=desc)
            data = q.range(start, start + step - 1).execute().data or []
            rows += data
            if len(data) < step:
                return rows
            start += step

    def insert(self, table, rows):
        rows = [_clean(table, r) for r in rows]
        if rows:
            self.sb.table(table).insert(rows).execute()

    def upsert(self, table, rows):
        rows = [_clean(table, r) for r in rows]
        if rows:
            self.sb.table(table).upsert(rows).execute()

    def update(self, table, key_col, key, data):
        self.sb.table(table).update(_clean(table, data)).eq(key_col, key).execute()

    def delete(self, table, key_col, key):
        self.sb.table(table).delete().eq(key_col, key).execute()


# --------------------------------------------------------------------------- SQLite (demo)
class SQLiteStore:
    mode = "demo"

    def __init__(self, path: str):
        self.lock = threading.Lock()
        self.con = sqlite3.connect(path, check_same_thread=False)
        self.con.row_factory = sqlite3.Row
        with self.lock:
            for t, cols in TABLES.items():
                pk = "kunci" if t == "pengaturan" else "id"
                defs = ", ".join(f"{c} {'PRIMARY KEY' if c == pk else ''}" for c in cols)
                self.con.execute(f"CREATE TABLE IF NOT EXISTS {t} ({defs})")
            self.con.commit()
            n = self.con.execute("SELECT COUNT(*) FROM produk").fetchone()[0]
        if n == 0:
            self.insert("produk", [
                dict(id=i, nama=n_, kategori=k, ikon=ik, harga_min=a, harga_max=b, harga_modal=0,
                     stok_awal=0, foto=None, aktif=True, urut=ix + 1)
                for ix, (i, n_, k, ik, a, b) in enumerate(SEED_PRODUK)])

    def _rows(self, table, cur):
        out = []
        for r in cur.fetchall():
            d = dict(r)
            for c in BOOL_COLS & d.keys():
                d[c] = bool(d[c]) if d[c] is not None else True
            out.append(d)
        return out

    def select(self, table, eq=None, gte=None, lte=None, order=None, desc=False):
        where, args = [], []
        for op, dct in (("=", eq), (">=", gte), ("<=", lte)):
            for k, v in (dct or {}).items():
                where.append(f"{k} {op} ?")
                args.append(v)
        sql = f"SELECT * FROM {table}" + (" WHERE " + " AND ".join(where) if where else "")
        if order:
            sql += f" ORDER BY {order} {'DESC' if desc else 'ASC'}"
        with self.lock:
            return self._rows(table, self.con.execute(sql, args))

    def _write(self, table, rows, verb):
        rows = [_clean(table, r) for r in rows]
        with self.lock:
            for r in rows:
                cols = list(r)
                self.con.execute(f"{verb} INTO {table} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                                 [r[c] for c in cols])
            self.con.commit()

    def insert(self, table, rows):
        self._write(table, rows, "INSERT")

    def upsert(self, table, rows):
        self._write(table, rows, "INSERT OR REPLACE")

    def update(self, table, key_col, key, data):
        data = _clean(table, data)
        if not data:
            return
        with self.lock:
            self.con.execute(f"UPDATE {table} SET {', '.join(f'{c}=?' for c in data)} WHERE {key_col}=?",
                             [*data.values(), key])
            self.con.commit()

    def delete(self, table, key_col, key):
        with self.lock:
            self.con.execute(f"DELETE FROM {table} WHERE {key_col}=?", [key])
            self.con.commit()


@st.cache_resource(show_spinner=False)
def store():
    url, key = _secret("SUPABASE_URL"), _secret("SUPABASE_KEY")
    if url and key:
        return SupabaseStore(url, key)
    return SQLiteStore(os.path.join(os.path.dirname(os.path.dirname(__file__)), "data_demo.sqlite"))


def refresh():
    """Hapus cache supaya data terbaru dibaca ulang."""
    st.cache_data.clear()


# --------------------------------------------------------------------------- bacaan (dengan cache singkat)
@st.cache_data(ttl=20, show_spinner=False)
def produk(only_active=False):
    rows = store().select("produk", order="urut")
    for r in rows:
        r["harga_min"] = int(r.get("harga_min") or 0)
        r["harga_max"] = int(r.get("harga_max") or r["harga_min"])
        r["harga_modal"] = int(r.get("harga_modal") or 0)
        r["stok_awal"] = int(r.get("stok_awal") or 0)
        r["aktif"] = r.get("aktif") is not False
        r["kategori"] = r.get("kategori") or "Lainnya"
        r["ikon"] = r.get("ikon") or "kotak"
    return [r for r in rows if r["aktif"]] if only_active else rows


@st.cache_data(ttl=20, show_spinner=False)
def pelanggan():
    return store().select("pelanggan", order="nama")


@st.cache_data(ttl=20, show_spinner=False)
def penjualan(dari: str, sampai: str):
    return store().select("penjualan", gte={"tanggal": dari}, lte={"tanggal": sampai}, order="waktu", desc=True)


@st.cache_data(ttl=20, show_spinner=False)
def penjualan_item(dari: str, sampai: str):
    return store().select("penjualan_item", gte={"tanggal": dari}, lte={"tanggal": sampai})


@st.cache_data(ttl=20, show_spinner=False)
def kulakan(dari: str, sampai: str):
    return store().select("kulakan", gte={"tanggal": dari}, lte={"tanggal": sampai}, order="waktu", desc=True)


@st.cache_data(ttl=20, show_spinner=False)
def kulakan_item(dari: str, sampai: str):
    return store().select("kulakan_item", gte={"tanggal": dari}, lte={"tanggal": sampai})


@st.cache_data(ttl=20, show_spinner=False)
def biaya(dari: str, sampai: str):
    return store().select("biaya", gte={"tanggal": dari}, lte={"tanggal": sampai}, order="tanggal", desc=True)


@st.cache_data(ttl=60, show_spinner=False)
def pengaturan() -> dict:
    return {r["kunci"]: r["nilai"] for r in store().select("pengaturan")}


def set_pengaturan(**kv):
    store().upsert("pengaturan", [{"kunci": k, "nilai": "" if v is None else str(v)} for k, v in kv.items()])
    refresh()


# --------------------------------------------------------------------------- tulisan
def tambah_pelanggan(nama, hp, alamat) -> dict:
    hp_digits = "".join(ch for ch in (hp or "") if ch.isdigit())
    if hp_digits:
        for c in pelanggan():
            if "".join(ch for ch in (c.get("hp") or "") if ch.isdigit()) == hp_digits:
                return c
    row = dict(id=new_id(), nama=nama.strip(), hp=(hp or "").strip(), alamat=(alamat or "").strip(),
               dibuat=now().isoformat())
    store().insert("pelanggan", [row])
    refresh()
    return row


def simpan_penjualan(jenis, cust, items, bayar, diterima, kasir) -> dict:
    t = now()
    modal_now = {p["id"]: p["harga_modal"] for p in produk()}
    total = sum(i["harga"] * i["qty"] for i in items)
    hpp = sum(modal_now.get(i["produk_id"], 0) * i["qty"] for i in items)
    diterima = diterima or total
    pid = new_id()
    nota = dict(
        id=pid, no_nota="MJ-" + t.strftime("%d%m%y-%H%M%S"), waktu=t.isoformat(),
        tanggal=t.date().isoformat(), jam=t.strftime("%H:%M"), jenis=jenis,
        pelanggan_id=(cust or {}).get("id", ""), pelanggan_nama=(cust or {}).get("nama", ""),
        pelanggan_hp=(cust or {}).get("hp", ""), pelanggan_alamat=(cust or {}).get("alamat", ""),
        total=total, hpp=hpp, bayar=bayar, diterima=diterima, kembali=diterima - total, kasir=kasir or "")
    store().insert("penjualan", [nota])
    rows = [dict(id=new_id(), penjualan_id=pid, tanggal=nota["tanggal"], produk_id=i["produk_id"],
                 nama=i["nama"], qty=i["qty"], harga=i["harga"],
                 modal=modal_now.get(i["produk_id"], 0), subtotal=i["harga"] * i["qty"]) for i in items]
    try:
        store().insert("penjualan_item", rows)
    except Exception:
        store().delete("penjualan", "id", pid)
        raise
    refresh()
    nota["items"] = rows
    return nota


def hapus_penjualan(pid):
    store().delete("penjualan_item", "penjualan_id", pid)
    store().delete("penjualan", "id", pid)
    refresh()


def simpan_kulakan(tanggal, pemasok, catatan, items, update_modal=True):
    t = now()
    kid = new_id()
    total = sum(i["harga"] * i["qty"] for i in items)
    store().insert("kulakan", [dict(id=kid, waktu=t.isoformat(), tanggal=tanggal, pemasok=pemasok,
                                    catatan=catatan, total=total)])
    store().insert("kulakan_item", [dict(id=new_id(), kulakan_id=kid, tanggal=tanggal, produk_id=i["produk_id"],
                                         nama=i["nama"], qty=i["qty"], harga=i["harga"],
                                         subtotal=i["harga"] * i["qty"]) for i in items])
    if update_modal:
        for i in items:
            store().update("produk", "id", i["produk_id"], {"harga_modal": i["harga"]})
    refresh()


def hapus_kulakan(kid):
    store().delete("kulakan_item", "kulakan_id", kid)
    store().delete("kulakan", "id", kid)
    refresh()
