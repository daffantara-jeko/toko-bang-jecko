"""Perhitungan pembukuan: pemasukan, HPP, laba kotor, biaya, laba bersih, stok."""
from __future__ import annotations

import calendar
from datetime import date, timedelta

import pandas as pd

from core import data

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September",
         "Oktober", "November", "Desember"]
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def bulan_range(y: int, m: int) -> tuple[str, str]:
    return date(y, m, 1).isoformat(), date(y, m, calendar.monthrange(y, m)[1]).isoformat()


def nama_bulan(y: int, m: int) -> str:
    return f"{BULAN[m - 1]} {y}"


def daftar_bulan(n=24) -> list[tuple[int, int]]:
    t = data.now().date()
    y, m, out = t.year, t.month, []
    for _ in range(n):
        out.append((y, m))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    return out


def tgl_indo(s: str) -> str:
    d = date.fromisoformat(s)
    return f"{HARI[d.weekday()]}, {d.day} {BULAN[d.month - 1]} {d.year}"


def _df(rows, cols):
    df = pd.DataFrame(rows)
    for c in cols:
        if c not in df:
            df[c] = pd.Series(dtype="object")
    return df


def ambil(d1: str, d2: str) -> dict[str, pd.DataFrame]:
    """Semua data pada rentang tanggal, dengan HPP yang sudah dihitung per baris barang."""
    pj = _df(data.penjualan(d1, d2), data.TABLES["penjualan"])
    it = _df(data.penjualan_item(d1, d2), data.TABLES["penjualan_item"])
    kl = _df(data.kulakan(d1, d2), data.TABLES["kulakan"])
    ki = _df(data.kulakan_item(d1, d2), data.TABLES["kulakan_item"])
    by = _df(data.biaya(d1, d2), data.TABLES["biaya"])
    for df, cols in ((pj, ["total", "hpp", "diterima", "kembali"]), (it, ["qty", "harga", "modal", "subtotal"]),
                     (kl, ["total"]), (ki, ["qty", "harga", "subtotal"]), (by, ["jumlah"])):
        for c in cols:
            df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0).astype(int)
    modal_now = {p["id"]: p["harga_modal"] for p in data.produk()}
    if len(it):
        # Kalau harga modal belum diisi saat barang terjual, pakai harga modal terbaru.
        it["modal_efektif"] = [m if m > 0 else modal_now.get(pid, 0) for m, pid in zip(it["modal"], it["produk_id"])]
        it["hpp"] = it["modal_efektif"] * it["qty"]
        it["laba"] = it["subtotal"] - it["hpp"]
        h = it.groupby("penjualan_id")["hpp"].sum()
        pj["hpp"] = pj["id"].map(h).fillna(0).astype(int)
    else:
        it["modal_efektif"] = it["hpp"] = it["laba"] = pd.Series(dtype=int)
        pj["hpp"] = 0
    return dict(penjualan=pj, item=it, kulakan=kl, kulakan_item=ki, biaya=by)


def ringkas(D: dict) -> dict:
    pj, by, kl = D["penjualan"], D["biaya"], D["kulakan"]
    pemasukan = int(pj["total"].sum())
    hpp = int(pj["hpp"].sum())
    biaya = int(by["jumlah"].sum())
    kulakan = int(kl["total"].sum())
    lk = pemasukan - hpp
    return dict(
        pemasukan=pemasukan, hpp=hpp, laba_kotor=lk, biaya=biaya, laba_bersih=lk - biaya,
        kulakan=kulakan, pengeluaran=kulakan + biaya, arus_kas=pemasukan - kulakan - biaya,
        nota=len(pj), cash=int(pj.loc[pj["bayar"] == "cash", "total"].sum()),
        qris=int(pj.loc[pj["bayar"] == "qris", "total"].sum()),
        antar=int((pj["jenis"] == "delivery").sum()), ambil=int((pj["jenis"] != "delivery").sum()),
        margin=(lk / pemasukan * 100) if pemasukan else 0,
    )


def harian(D: dict, d1: str, d2: str) -> pd.DataFrame:
    """Akumulasi per hari: pemasukan, HPP, laba kotor, kulakan, biaya, laba bersih, arus kas."""
    days = pd.date_range(d1, d2).strftime("%Y-%m-%d")
    pj, kl, by = D["penjualan"], D["kulakan"], D["biaya"]
    g = lambda df, col: df.groupby("tanggal")[col].sum() if len(df) else pd.Series(dtype=int)
    out = pd.DataFrame(index=days)
    out["Jumlah nota"] = pj.groupby("tanggal").size() if len(pj) else 0
    out["Pemasukan"] = g(pj, "total")
    out["Cash"] = g(pj[pj["bayar"] == "cash"], "total") if len(pj) else 0
    out["QRIS"] = g(pj[pj["bayar"] == "qris"], "total") if len(pj) else 0
    out["HPP (modal terjual)"] = g(pj, "hpp")
    out = out.fillna(0)
    out["Laba kotor"] = out["Pemasukan"] - out["HPP (modal terjual)"]
    out["Kulakan"] = g(kl, "total")
    out["Biaya operasional"] = g(by, "jumlah")
    out = out.fillna(0).astype(int)
    out["Laba bersih"] = out["Laba kotor"] - out["Biaya operasional"]
    out["Arus kas"] = out["Pemasukan"] - out["Kulakan"] - out["Biaya operasional"]
    out.index.name = "Tanggal"
    return out


def per_bulan(n_bulan=12) -> pd.DataFrame:
    bl = list(reversed(daftar_bulan(n_bulan)))
    d1, d2 = bulan_range(*bl[0])[0], bulan_range(*bl[-1])[1]
    D = ambil(d1, d2)
    rows = []
    for y, m in bl:
        a, b = bulan_range(y, m)
        sub = {k: (v[(v["tanggal"] >= a) & (v["tanggal"] <= b)] if len(v) else v) for k, v in D.items()}
        r = ringkas(sub)
        r["Bulan"] = f"{BULAN[m - 1][:3]} {str(y)[2:]}"
        rows.append(r)
    return pd.DataFrame(rows)


def per_produk(D: dict) -> pd.DataFrame:
    it = D["item"]
    if not len(it):
        return pd.DataFrame(columns=["Barang", "Terjual", "Pemasukan", "HPP", "Laba kotor"])
    g = it.groupby("nama").agg(Terjual=("qty", "sum"), Pemasukan=("subtotal", "sum"), HPP=("hpp", "sum"),
                                Laba=("laba", "sum")).reset_index().rename(columns={"nama": "Barang", "Laba": "Laba kotor"})
    return g.sort_values("Pemasukan", ascending=False)


def stok() -> pd.DataFrame:
    masuk = pd.DataFrame(data.kulakan_item("2000-01-01", "2999-12-31"))
    keluar = pd.DataFrame(data.penjualan_item("2000-01-01", "2999-12-31"))
    mi = masuk.groupby("produk_id")["qty"].sum() if len(masuk) else {}
    ko = keluar.groupby("produk_id")["qty"].sum() if len(keluar) else {}
    rows = []
    for p in data.produk():
        a, b = int(mi.get(p["id"], 0)), int(ko.get(p["id"], 0))
        rows.append({"id": p["id"], "Barang": p["nama"], "Kelompok": p["kategori"], "Stok awal": p["stok_awal"],
                     "Masuk (kulakan)": a, "Keluar (terjual)": b, "Sisa stok": p["stok_awal"] + a - b,
                     "Harga modal": p["harga_modal"], "Nilai stok": max(0, p["stok_awal"] + a - b) * p["harga_modal"]})
    return pd.DataFrame(rows)


def hari_ini() -> str:
    return data.now().date().isoformat()


def kemarin(s: str) -> str:
    return (date.fromisoformat(s) - timedelta(days=1)).isoformat()
