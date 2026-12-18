"""Tampilan bersama: gaya tombol besar, gambar produk, nota, dan login."""
from __future__ import annotations

import base64
import hashlib
import html
import io

import streamlit as st
import streamlit.components.v1 as components

from core import data

KATEGORI = ["Le Minerale", "Aqua", "VIT", "Cleo", "Nestle", "Gas", "Lainnya"]
WARNA = {"Le Minerale": "#0a7d3b", "Aqua": "#0057b8", "VIT": "#d4202a", "Cleo": "#1d9bd1",
         "Nestle": "#2b4c9b", "Gas": "#e07b00", "Lainnya": "#7a5a2a"}
IKON = {"galon": "Galon", "botol": "Botol sedang", "botol_besar": "Botol besar", "botol_kecil": "Botol kecil",
        "gelas": "Gelas / cup", "gas_melon": "Gas melon 3 kg", "gas_besar": "Tabung gas besar",
        "teh": "Botol teh", "kotak": "Dus / lainnya"}


def rp(n) -> str:
    return "Rp " + f"{int(round(n or 0)):,}".replace(",", ".")


def angka(n) -> str:
    return f"{int(round(n or 0)):,}".replace(",", ".")


def esc(s) -> str:
    return html.escape(str(s or ""))


# --------------------------------------------------------------------------- gaya
# Design system: kanvas putih ala Zalora, kartu ala Kick Avenue, tenang ala Senikersku,
# dengan ukuran yang diperbesar untuk pengguna 40–60 tahun.
T = dict(bg="#FFFFFF", surface="#F5F5F5", border="#E0E0E0", ink="#1A1A1A", text2="#555555",
         text3="#666666", success="#166B3F", success_bg="#E6F4EC", danger="#B42318",
         danger_bg="#FDECEC", warning="#8A5A00", warning_bg="#FFF4E0")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap');
:root { --ink:#1A1A1A; --surface:#F5F5F5; --line:#E0E0E0; --t2:#555555; }
html, body, .stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp button,
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp td, .stApp th, .stApp div[data-testid="stMarkdownContainer"],
.stApp [data-testid="stMetricValue"], .stApp [data-testid="stMetricLabel"] {
  font-family: 'Plus Jakarta Sans', Inter, system-ui, sans-serif !important; }
.stApp { background:#FFFFFF; color:#1A1A1A; }
.stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea { font-size: 18px; }
.stApp h1 { font-size: 28px !important; font-weight: 700 !important; }
.stApp h2 { font-size: 26px !important; font-weight: 700 !important; }
.stApp h3 { font-size: 24px !important; font-weight: 700 !important; letter-spacing:-.01em; }
.stApp h4 { font-size: 20px !important; font-weight: 700 !important; }
[data-testid="stCaptionContainer"], .stApp small { color:#555555 !important; font-size:16px !important; }
.block-container { max-width: 1240px; padding-top: 1.2rem !important; }
header[data-testid="stHeader"] { background: transparent; }

/* tombol */
.stButton button, .stDownloadButton button, .stFormSubmitButton button, .stLinkButton a {
  min-height: 52px; border-radius: 12px !important; font-weight: 600; box-shadow:none !important; }
.stButton button p, .stDownloadButton button p, .stFormSubmitButton button p { font-size: 18px !important; font-weight: 600; }
button[kind="primary"], button[kind="primaryFormSubmit"] { background:#1A1A1A !important; border:1px solid #1A1A1A !important; color:#fff !important; }
button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover { background:#333 !important; border-color:#333 !important; }
button[kind="secondary"], button[kind="secondaryFormSubmit"] { background:#fff !important; border:1px solid #E0E0E0 !important; color:#1A1A1A !important; }
button[kind="secondary"]:hover { border-color:#1A1A1A !important; }
button:disabled { opacity:.35 !important; }
.st-key-bigbtn button { min-height: 132px; border-radius: 16px !important; }
.st-key-bigbtn button p { font-size: 26px !important; font-weight: 700; line-height: 1.3; white-space: normal !important; }
.st-key-keypad button { min-height: 68px; }
.st-key-keypad button p { font-size: 28px !important; font-weight: 700; }

/* kolom isian */
.stApp input, .stApp textarea, [data-baseweb="select"] > div { border-radius: 10px !important; }
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div { background:#F5F5F5 !important; border-color:#F5F5F5 !important; }
[data-baseweb="input"]:focus-within { border-color:#1A1A1A !important; }
[class*="st-key-pcari"] [data-baseweb="input"], .st-key-cari [data-baseweb="input"] { border-radius: 999px !important; padding-left:8px; }

/* chip kategori (pills) */
[data-testid="stButtonGroup"] button { min-height: 46px; border-radius: 10px !important; padding: 0 16px !important; }
[data-testid="stButtonGroup"] button p { font-size: 17px !important; font-weight: 600; }
button[kind="pills"], button[kind="segmented_control"] { background:#fff !important; border:1px solid #E0E0E0 !important; color:#1A1A1A !important; }
button[kind="pillsActive"], button[kind="segmented_controlActive"] { background:#1A1A1A !important; border:1px solid #1A1A1A !important; color:#fff !important; }
button[kind="pillsActive"] p, button[kind="segmented_controlActive"] p { color:#fff !important; }

/* kartu & panel */
[data-testid="stVerticalBlockBorderWrapper"], .stApp [data-testid="stContainer"] { border-radius: 12px !important; }
[data-testid="stMetric"] { border-radius: 12px !important; border-color:#E0E0E0 !important; padding: 16px 18px !important; }
[data-testid="stMetricLabel"] p { font-size: 16px !important; color:#555555 !important; font-weight:600; }
[data-testid="stMetricValue"] { font-size: 26px !important; font-weight: 800 !important; letter-spacing:-.02em; }
[data-testid="stMetricValue"] div, [data-testid="stMetricDelta"] div { overflow: visible !important; text-overflow: clip !important; white-space: normal !important; }
[data-testid="stMetricLabel"] div { white-space: normal !important; overflow: visible !important; }
[data-testid="stMetricDelta"] { font-size: 15px !important; }
[data-testid="stTopNavLinkContainer"] a, [data-testid="stTopNavLink"] { font-size: 17px !important; }
[data-testid="stExpander"] details { border-radius: 12px !important; border-color:#E0E0E0 !important; }
[data-testid="stSidebar"] { background:#FFFFFF; border-right:1px solid #E0E0E0; }

/* header toko */
.topstrip { background:#1A1A1A; color:#fff; font-size:14px; font-weight:600; letter-spacing:.08em; text-transform:uppercase;
  text-align:center; padding:8px 12px; border-radius:10px; margin-bottom:10px; }
.brand { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:4px 16px;
  padding: 6px 2px 14px; border-bottom:1px solid #E0E0E0; margin-bottom:18px; }
.brand b { font-size:26px; font-weight:800; letter-spacing:-.02em; }
.brand span { color:#555555; font-size:16px; font-weight:600; }

/* kartu produk */
.pimg { position:relative; display:flex; justify-content:center; align-items:center; aspect-ratio:1/1; width:100%;
  background:#F5F5F5; border-radius:10px; overflow:hidden; }
.pimg img { width:78%; height:78%; object-fit:contain; }
.pimg img.foto { width:100%; height:100%; object-fit:cover; }
.pqty { position:absolute; top:8px; left:8px; background:#1A1A1A; color:#fff; font-weight:700; font-size:15px;
  border-radius:999px; padding:2px 10px; }
.pbrand { color:#555555; font-size:14px; font-weight:700; letter-spacing:.04em; text-transform:uppercase; margin:10px 0 2px; }
.pname { color:#1A1A1A; font-size:18px; font-weight:600; line-height:1.3; min-height:2.6em; display:-webkit-box;
  -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }
.pprice { color:#1A1A1A; font-size:19px; font-weight:700; margin:4px 0 6px; }
.secthead { display:flex; justify-content:space-between; align-items:baseline; margin:22px 0 6px; }
.secthead b { font-size:22px; font-weight:700; }
.secthead span { color:#555555; font-size:16px; }

/* langkah, total, status */
.step { display:flex; flex-wrap:wrap; gap:8px; margin: 2px 0 14px; }
.step span { padding:6px 14px; border-radius:999px; border:1px solid #E0E0E0; color:#555555; font-size:15px; font-weight:600; }
.step span.done { color:#1A1A1A; border-color:#1A1A1A; }
.step span.on { background:#1A1A1A; border-color:#1A1A1A; color:#fff; }
.total-box { background:#F5F5F5; color:#1A1A1A; border-radius:12px; padding:16px 20px; display:flex;
  justify-content:space-between; align-items:baseline; font-size:20px; font-weight:600; margin:10px 0; }
.total-box b { font-size:36px; font-weight:800; letter-spacing:-.02em; }
.okbox { background:#E6F4EC; color:#166B3F; border-radius:12px; padding:18px 20px; font-size:22px; font-weight:700; margin-bottom:12px; }
.st-key-cartbar { position: fixed; bottom: 0; left: 50%; transform: translateX(-50%); width: min(1100px, 100%);
  z-index: 999; background:#fff; border-top:1px solid #E0E0E0; padding: 10px 16px 14px;
  box-shadow: 0 -8px 20px rgba(0,0,0,.06); }
.st-key-cartbar [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; }
.st-key-cartbar [data-testid="stColumn"] { min-width: 0 !important; }
.st-key-keypad [data-testid="stHorizontalBlock"], [class*="st-key-duo"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; }
.st-key-keypad [data-testid="stColumn"], [class*="st-key-duo"] [data-testid="stColumn"] { min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }
.st-key-bigbtn + div [data-testid="stCaptionContainer"] { text-align:center; }
.block-container { padding-bottom: 9rem !important; }
[role="dialog"] p, [role="dialog"] label, [role="dialog"] input { font-size: 18px !important; font-family:'Plus Jakarta Sans', Inter, sans-serif !important; }
[role="dialog"] h3 { font-size: 22px !important; }
[role="dialog"] .pimg, .pimg.kecil { width: 120px; margin: 0 auto; }
.pimg.mini { width: 72px; }
.whobox { background:#F5F5F5; border-radius:12px; padding:14px 18px; margin: 6px 0 12px; font-size:18px; line-height:1.5; }
.whobox b { font-size:19px; }
.st-key-cartbar h3 { margin:0 !important; font-size:22px !important; }
@media (max-width: 640px) {
  .block-container { padding: .8rem .8rem 3rem !important; }
  .brand b { font-size:22px; }
  .pname { font-size:17px; } .pprice { font-size:18px; }
}
</style>
"""


def setup(title: str, icon: str = "💧", layout: str = "centered"):
    st.set_page_config(page_title=title, page_icon=icon, layout=layout)
    st.markdown(CSS, unsafe_allow_html=True)
    if data.store().mode == "demo":
        st.warning("Mode DEMO: database Supabase belum disambungkan, data hanya sementara. "
                   "Isi SUPABASE_URL dan SUPABASE_KEY di Secrets (lihat README).")


def brand(subtitle: str, strip: str | None = "Air galon · Air mineral · Gas LPG"):
    s = data.pengaturan()
    from core.laporan import tgl_indo
    if strip:
        st.markdown(f'<div class="topstrip">{esc(strip)}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="brand"><b>{esc(s.get("nama_toko") or "Toko Bang Jecko")}</b>'
                f'<span>{esc(subtitle)} · {esc(tgl_indo(data.now().date().isoformat()))}</span></div>',
                unsafe_allow_html=True)


# --------------------------------------------------------------------------- gambar produk
def _svg(ikon: str, warna: str, label: str) -> str:
    lbl = esc(label.upper()[:11])
    txt = (f'<text x="60" y="{{y}}" text-anchor="middle" font-family="Arial,sans-serif" font-weight="700" '
           f'font-size="{{fs}}" fill="#fff" textLength="{{tl}}" lengthAdjust="spacingAndGlyphs">{lbl}</text>')
    _t = txt
    txt = type("T", (), {"format": staticmethod(lambda y, fs: _t.format(y=y, fs=fs, tl=min(54, len(lbl) * fs * 0.62)))})()
    w = warna
    if ikon == "galon":
        body = (f'<rect x="48" y="6" width="24" height="12" rx="3" fill="{w}"/>'
                f'<path d="M50 18h20l4 10H46z" fill="#cfe6fb"/>'
                f'<rect x="22" y="28" width="76" height="86" rx="18" fill="#cfe6fb" stroke="#9cc8ef" stroke-width="3"/>'
                f'<rect x="25" y="52" width="70" height="59" rx="14" fill="#7fbff2"/>'
                f'<rect x="30" y="58" width="60" height="26" rx="6" fill="{w}"/>' + txt.format(y=76, fs=13))
    elif ikon in ("botol", "botol_besar", "botol_kecil"):
        bw, top = {"botol": (30, 14), "botol_besar": (40, 6), "botol_kecil": (26, 34)}[ikon]
        x = 60 - bw / 2
        body = (f'<rect x="{60 - 7}" y="{top}" width="14" height="10" rx="2" fill="{w}"/>'
                f'<path d="M{60 - 8} {top + 10}h16l{bw / 2 - 8} 16v{110 - top - 26}a6 6 0 0 1-6 6H{x + 6}'
                f'a6 6 0 0 1-6-6V{top + 26}z" fill="#d7ecfb" stroke="#9cc8ef" stroke-width="2"/>'
                f'<rect x="{x}" y="{top + 44}" width="{bw}" height="22" fill="{w}"/>'
                + _t.format(y=top + 59, fs=9, tl=min(bw - 4, len(lbl) * 9 * 0.62)))
        body = f'<g transform="translate(-22 0)">{body}</g><g transform="translate(22 0)">{body}</g>'
    elif ikon == "gelas":
        cup = (f'<path d="M{{x}} 40h30l-4 60h-22z" fill="#d7ecfb" stroke="#9cc8ef" stroke-width="2"/>'
               f'<rect x="{{x2}}" y="34" width="34" height="8" rx="2" fill="{w}"/>'
               f'<rect x="{{x3}}" y="60" width="26" height="16" fill="{w}"/>')
        body = "".join(cup.format(x=x, x2=x - 2, x3=x + 2) for x in (10, 45, 80))
        body = f'<g transform="translate(0 -6)">{body}</g>' + f'<rect x="8" y="98" width="104" height="18" rx="4" fill="{w}"/>' + txt.format(y=111, fs=11)
    elif ikon in ("gas_melon", "gas_besar"):
        if ikon == "gas_melon":
            col, x, ww = "#3faa3f", 32, 56
        else:
            col, x, ww = w, 24, 72
        body = (f'<rect x="50" y="6" width="20" height="12" rx="3" fill="#888"/>'
                f'<path d="M{x + 8} 18h{ww - 16}l8 12H{x}z" fill="{col}"/>'
                f'<rect x="{x}" y="30" width="{ww}" height="78" rx="22" fill="{col}"/>'
                f'<rect x="{x}" y="58" width="{ww}" height="5" fill="#ffffff66"/>'
                f'<rect x="{x + 6}" y="104" width="{ww - 12}" height="10" rx="3" fill="#555"/>'
                + txt.format(y=88, fs=12))
    elif ikon == "teh":
        body = (f'<rect x="51" y="8" width="18" height="12" rx="3" fill="#2e7d32"/>'
                f'<path d="M48 20h24l10 20v66a8 8 0 0 1-8 8H46a8 8 0 0 1-8-8V40z" fill="#c8a25a" stroke="#a88540" stroke-width="2"/>'
                f'<rect x="38" y="52" width="44" height="34" fill="#2e7d32"/>'
                f'<path d="M60 58c10 2 12 12 4 20-8-4-10-14-4-20z" fill="#9be38f"/>')
    else:
        body = (f'<path d="M14 40l46-22 46 22v58l-46 18-46-18z" fill="#e8d6b4" stroke="#b9a27a" stroke-width="2"/>'
                f'<path d="M14 40l46 20 46-20M60 60v56" stroke="#b9a27a" stroke-width="2" fill="none"/>'
                f'<rect x="20" y="66" width="34" height="20" fill="{w}" transform="skewY(22) translate(0 -26)"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" width="110" height="110">{body}</svg>'


def gambar_src(p: dict) -> str:
    if p.get("foto"):
        return p["foto"]
    warna = WARNA.get(p.get("kategori"), "#555")
    if p.get("ikon") == "gas_besar":
        warna = "#e0408a" if "5,5" in p.get("nama", "") or "5.5" in p.get("nama", "") else "#1f6fd1"
    label = p.get("kategori") if p.get("kategori") not in ("Lainnya", "Gas") else p.get("nama", "").split()[-1]
    if p.get("ikon") in ("gas_melon", "gas_besar"):
        label = "3 KG" if p["ikon"] == "gas_melon" else ("5,5 KG" if "5" in p.get("nama", "") and "12" not in p.get("nama", "") else "12 KG")
    svg = _svg(p.get("ikon") or "kotak", warna, label or "")
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def rentang(p) -> str:
    return rp(p["harga_min"]) if p["harga_min"] == p["harga_max"] else f"{rp(p['harga_min'])} – {angka(p['harga_max'])}"


def grid_produk(produk: list[dict], key: str, qty: dict | None = None, info=rentang,
                tombol: str = "+ Tambah") -> str | None:
    """Katalog ala e-commerce: cari + chip kategori, lalu kartu (gambar di atas, nama & harga di bawah).
    Mengembalikan id barang yang tombolnya diketuk."""
    qty = qty or {}
    clicked = None
    kats = [k for k in KATEGORI if any(p["kategori"] == k for p in produk)]
    kats += sorted({p["kategori"] for p in produk} - set(KATEGORI))
    cari = st.text_input("Cari barang", key=f"pcari_{key}", placeholder="🔍  Cari barang, mis. aqua, gas…",
                         label_visibility="collapsed")
    pilih = st.pills("Kategori", ["Semua"] + kats, default="Semua", key=f"pkat_{key}",
                     label_visibility="collapsed") or "Semua"
    q = cari.strip().lower()
    tampil = [p for p in produk if (pilih == "Semua" or p["kategori"] == pilih)
              and (not q or q in (p["nama"] + " " + p["kategori"]).lower())]
    if not tampil:
        st.info("Barang tidak ditemukan. Coba kata lain atau pilih kategori “Semua”.")
        return None
    for k in [k for k in kats if any(p["kategori"] == k for p in tampil)]:
        ps = [p for p in tampil if p["kategori"] == k]
        st.markdown(f"<div class='secthead'><b>{esc(k)}</b><span>{len(ps)} barang</span></div>",
                    unsafe_allow_html=True)
        with st.container(horizontal=True, wrap=True, gap="small"):
            for p in ps:
                with st.container(border=True, width=172):
                    n = qty.get(p["id"])
                    badge = f"<span class='pqty'>×{n}</span>" if n else ""
                    cls = " class='foto'" if p.get("foto") else ""
                    st.markdown(
                        f"<div class='pimg'>{badge}<img{cls} src='{gambar_src(p)}' alt=''></div>"
                        f"<div class='pbrand'>{esc(p['kategori'])}</div>"
                        f"<div class='pname'>{esc(p['nama'])}</div>"
                        f"<div class='pprice'>{esc(info(p))}</div>", unsafe_allow_html=True)
                    if st.button(tombol, key=f"{key}_{p['id']}", width="stretch",
                                 type="primary" if n else "secondary"):
                        clicked = p["id"]
    return clicked


def pilihan_harga(p) -> list[int]:
    lo, hi = p["harga_min"], max(p["harga_max"], p["harga_min"])
    if lo == hi:
        return [lo]
    step = 500 if hi - lo <= 3000 else 1000
    while (hi - lo) / step > 10:
        step *= 2
    out = list(range(lo, hi, step))
    return out + [hi]


def steps(keys: list[str], cur: str, names: dict):
    i = keys.index(cur) if cur in keys else 0
    st.markdown("<div class='step'>" + "".join(
        f"<span class='{'on' if j == i else 'done' if j < i else ''}'>{j + 1}. {names[k]}</span>"
        for j, k in enumerate(keys)) + "</div>",
        unsafe_allow_html=True)


def total_box(label, value):
    st.markdown(f"<div class='total-box'><span>{esc(label)}</span><b>{rp(value)}</b></div>", unsafe_allow_html=True)


# --------------------------------------------------------------------------- nota
def nota_lines(o: dict) -> list[dict]:
    s = data.pengaturan()
    L = [dict(c=(s.get("nama_toko") or "Toko Bang Jecko").upper(), b=1, big=1)]
    if s.get("alamat_toko"):
        L.append(dict(c=s["alamat_toko"]))
    if s.get("hp_toko"):
        L.append(dict(c="Telp/WA " + s["hp_toko"]))
    L += [dict(hr=1), dict(l="No", r=o["no_nota"]),
          dict(l="Tanggal", r=f"{o['tanggal'][8:10]}/{o['tanggal'][5:7]}/{o['tanggal'][:4]} {o['jam']}")]
    if o.get("kasir"):
        L.append(dict(l="Kasir", r=o["kasir"]))
    L.append(dict(l="Jenis", r="Diantar" if o["jenis"] == "delivery" else "Ambil sendiri"))
    if o["jenis"] == "delivery":
        L += [dict(hr=1), dict(t="Kepada: " + (o.get("pelanggan_nama") or ""), b=1)]
        if o.get("pelanggan_hp"):
            L.append(dict(t=o["pelanggan_hp"]))
        if o.get("pelanggan_alamat"):
            L.append(dict(t=o["pelanggan_alamat"]))
    L.append(dict(hr=1))
    for i in o["items"]:
        L += [dict(t=i["nama"]), dict(l=f"  {i['qty']} x {angka(i['harga'])}", r=angka(i["qty"] * i["harga"]))]
    L += [dict(hr=1), dict(l="TOTAL", r=rp(o["total"]), b=1, big=1),
          dict(l="Bayar", r="CASH" if o["bayar"] == "cash" else "QRIS")]
    if o["bayar"] == "cash":
        L += [dict(l="Diterima", r=rp(o["diterima"])), dict(l="Kembali", r=rp(o["kembali"]))]
    L += [dict(hr=1), dict(c=s.get("catatan_nota") or "Terima kasih sudah berbelanja!")]
    return L


def nota_html_body(o) -> str:
    out = []
    for L in nota_lines(o):
        cl = (" b" if L.get("b") else "") + (" big" if L.get("big") else "")
        if L.get("hr"):
            out.append('<div class="hr"></div>')
        elif "c" in L:
            out.append(f'<div class="c{cl}">{esc(L["c"])}</div>')
        elif "t" in L:
            out.append(f'<div class="{cl}">{esc(L["t"])}</div>')
        else:
            out.append(f'<div class="lr{cl}"><span>{esc(L["l"])}</span><span>{esc(L["r"])}</span></div>')
    return "".join(out)


def _kertas() -> int:
    return 80 if str(data.pengaturan().get("kertas")) == "80" else 58


def nota_doc(o, auto_print=False) -> str:
    w = _kertas()
    script = "<script>addEventListener('load',function(){setTimeout(function(){print()},400)})</script>" if auto_print else ""
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Nota {esc(o['no_nota'])}</title>
<style>@page{{size:{w}mm auto;margin:0}}body{{margin:0;background:#fff;color:#000;font:12px/1.35 "Courier New",monospace}}
.n{{width:{w}mm;padding:3mm;box-sizing:border-box}}.c{{text-align:center}}.lr{{display:flex;justify-content:space-between;gap:6px}}
.lr span:last-child{{text-align:right}}.b{{font-weight:700}}.big{{font-size:15px}}.hr{{border-top:1px dashed #000;margin:4px 0}}
button{{font:700 18px sans-serif;padding:12px 22px;margin:10px 0;border-radius:10px;border:0;background:#1A1A1A;color:#fff}}@media print{{button{{display:none}}}}</style>
</head><body><button onclick="print()">Cetak nota</button><div class="n">{nota_html_body(o)}</div>{script}</body></html>"""


def tampil_nota(o, key="nota"):
    """Pratinjau nota + tombol cetak langsung + unduh gambar/HTML."""
    body = nota_html_body(o)
    n = len(nota_lines(o))
    components.html(f"""<style>body{{margin:0;font-family:sans-serif}}
.n{{background:#fff;color:#000;width:300px;margin:6px auto;padding:14px;font:14px/1.4 "Courier New",monospace;box-shadow:0 2px 10px rgba(0,0,0,.2)}}
.c{{text-align:center}}.lr{{display:flex;justify-content:space-between;gap:8px}}.lr span:last-child{{text-align:right}}
.b{{font-weight:700}}.big{{font-size:17px}}.hr{{border-top:1px dashed #000;margin:5px 0}}
.p{{display:block;margin:8px auto;font:700 20px sans-serif;padding:14px 26px;border:0;border-radius:12px;background:#1A1A1A;color:#fff;cursor:pointer}}
@media print{{.p{{display:none}}.n{{box-shadow:none;width:{_kertas() - 6}mm;padding:0;margin:0}}@page{{size:{_kertas()}mm auto;margin:2mm}}}}</style>
<button class="p" onclick="window.print()">🖨️ CETAK NOTA</button><div class="n">{body}</div>""",
                      height=120 + n * 21 + 40, scrolling=False)
    c1, c2 = st.columns(2)
    c1.download_button("Simpan gambar nota (PNG)", nota_png(o), f"nota-{o['no_nota']}.png", "image/png",
                       key=key + "_png", width="stretch")
    c2.download_button("Simpan nota (file cetak)", nota_doc(o, True).encode(), f"nota-{o['no_nota']}.html",
                       "text/html", key=key + "_html", width="stretch")
    st.caption("Kalau tombol CETAK tidak muncul jendela cetak, pakai “Simpan gambar nota” lalu cetak lewat "
               "aplikasi printer Bluetooth (mis. RawBT), atau kirim gambarnya ke WhatsApp pelanggan.")


def nota_png(o) -> bytes:
    from PIL import Image, ImageDraw, ImageFont
    W = 576 if _kertas() == 80 else 384
    pad, fs = 12, 22 if W < 400 else 26

    def font(big):
        try:
            return ImageFont.load_default(size=int(fs * (1.2 if big else 1)))
        except TypeError:
            return ImageFont.load_default()
    tmp = ImageDraw.Draw(Image.new("L", (W, 10)))

    def tw(s, f):
        return tmp.textlength(s, font=f)

    def wrap(s, f):
        out, cur = [], ""
        for w in str(s).split(" "):
            t = (cur + " " + w).strip()
            if tw(t, f) > W - 2 * pad and cur:
                out.append(cur)
                cur = w
            else:
                cur = t
        return out + [cur]
    ops, y = [], pad
    for L in nota_lines(o):
        f = font(L.get("big"))
        h = int(fs * (1.2 if L.get("big") else 1) * 1.4)
        b = 1 if L.get("b") else 0
        if L.get("hr"):
            ops.append(("hr", y + h // 2))
            y += h
        elif "c" in L or "t" in L:
            for s in wrap(L.get("c", L.get("t")), f):
                x = (W - tw(s, f)) / 2 if "c" in L else pad
                ops.append(("t", x, y, s, f, b))
                y += h
        else:
            ops.append(("t", pad, y, L["l"], f, b))
            if tw(L["l"], f) + tw(L["r"], f) + 12 > W - 2 * pad:
                y += h
            ops.append(("t", W - pad - tw(L["r"], f), y, L["r"], f, b))
            y += h
    img = Image.new("RGB", (W, y + pad * 2), "white")
    d = ImageDraw.Draw(img)
    for op in ops:
        if op[0] == "hr":
            for x in range(pad, W - pad, 10):
                d.line([(x, op[1]), (x + 6, op[1])], fill="black", width=2)
        else:
            _, x, yy, s, f, b = op
            d.text((x, yy), s, font=f, fill="black", stroke_width=b, stroke_fill="black")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


# --------------------------------------------------------------------------- login
def _hash(s: str) -> str:
    return hashlib.sha256(("bj:" + s).encode()).hexdigest()


def cek_kunci(jenis: str, isian: str) -> bool:
    """jenis: 'kasir' (PIN kasir) atau 'owner' (password owner)."""
    s = data.pengaturan()
    h = s.get(f"hash_{jenis}")
    if h:
        return _hash(isian) == h
    default = data._secret("KASIR_PIN" if jenis == "kasir" else "OWNER_PASSWORD") or ("1234" if jenis == "kasir" else "owner123")
    return isian == str(default)


def ganti_kunci(jenis: str, baru: str):
    data.set_pengaturan(**{f"hash_{jenis}": _hash(baru)})


def kunci_masih_bawaan(jenis: str) -> bool:
    return not data.pengaturan().get(f"hash_{jenis}") and not data._secret("KASIR_PIN" if jenis == "kasir" else "OWNER_PASSWORD")
