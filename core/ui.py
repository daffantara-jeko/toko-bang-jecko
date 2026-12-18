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
CSS = """
<style>
html, body, [class*="st-"] { font-size: 18px; }
h1 { font-size: 2rem !important; } h2 { font-size: 1.6rem !important; } h3 { font-size: 1.3rem !important; }
.stButton button, .stDownloadButton button, .stFormSubmitButton button {
  min-height: 3.2rem; font-size: 1.1rem !important; font-weight: 700; border-radius: 12px; }
.stButton button p, .stDownloadButton button p { font-size: 1.1rem !important; font-weight: 700; }
.st-key-bigbtn button { min-height: 8rem; }
.st-key-bigbtn button p { font-size: 1.6rem !important; line-height: 1.3; white-space: normal !important; }
.st-key-bigbtn [data-testid="stColumn"]:nth-child(2) button[kind="primary"] { background:#e07b00; border-color:#e07b00; }
.st-key-keypad button { min-height: 4.2rem; }
.st-key-keypad button p { font-size: 1.8rem !important; }
input, textarea { font-size: 1.15rem !important; }
.pimg { display:flex; justify-content:center; align-items:center; height:110px; }
.pimg img { max-height:110px; max-width:100%; border-radius:10px; }
.pprice { text-align:center; color:#56667a; font-size:.9rem; margin:-.3rem 0 .2rem; }
.pqty { text-align:center; font-weight:700; color:#fff; background:#e07b00; border-radius:99px; padding:0 .6rem; display:inline-block; }
.total-box { background:#eef4fb; color:#0d1b2a; border-radius:14px; padding:14px 18px; display:flex; justify-content:space-between; align-items:baseline; font-size:1.3rem; margin:.6rem 0; }
.total-box b { font-size:2rem; }
.step { display:flex; flex-wrap:wrap; gap:6px; margin-bottom:.6rem; }
.step span { padding:3px 12px; border-radius:99px; background:#eef4fb; color:#56667a; font-size:.9rem; }
.step span.on { background:#e07b00; color:#fff; font-weight:700; }
.brand { background:#0057b8; color:#fff; border-radius:16px; padding:14px 20px; margin-bottom:1rem; display:flex; justify-content:space-between; flex-wrap:wrap; gap:6px; align-items:center; }
.brand b { font-size:1.6rem; }
@media (max-width: 640px) { .block-container { padding: 1rem .6rem 4rem !important; } }
</style>
"""


def setup(title: str, icon: str = "💧", layout: str = "centered"):
    st.set_page_config(page_title=title, page_icon=icon, layout=layout)
    st.markdown(CSS, unsafe_allow_html=True)
    if data.store().mode == "demo":
        st.warning("Mode DEMO: database Supabase belum disambungkan, data hanya sementara. "
                   "Isi SUPABASE_URL dan SUPABASE_KEY di Secrets (lihat README).")


def brand(subtitle: str):
    s = data.pengaturan()
    st.markdown(f'<div class="brand"><b>{esc(s.get("nama_toko") or "Toko Bang Jecko")}</b>'
                f'<span>{esc(subtitle)}</span></div>', unsafe_allow_html=True)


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


def grid_produk(produk: list[dict], key: str, qty: dict | None = None, info=rentang) -> str | None:
    """Kartu produk: gambar di atas, nama (tombol) di bawah. Mengembalikan id yang diketuk."""
    qty = qty or {}
    clicked = None
    kats = KATEGORI + sorted({p["kategori"] for p in produk} - set(KATEGORI))
    for k in kats:
        ps = [p for p in produk if p["kategori"] == k]
        if not ps:
            continue
        st.markdown(f"#### <span style='color:{WARNA.get(k, '#555')}'>■</span> {esc(k)}", unsafe_allow_html=True)
        with st.container(horizontal=True, wrap=True, gap="small"):
            for p in ps:
                with st.container(border=True, width=165):
                    n = qty.get(p["id"])
                    badge = f"<div style='text-align:center'><span class='pqty'>×{n}</span></div>" if n else "<div style='height:1.4rem'></div>"
                    st.markdown(f"{badge}<div class='pimg'><img src='{gambar_src(p)}' alt=''></div>"
                                f"<div class='pprice'>{esc(info(p))}</div>", unsafe_allow_html=True)
                    if st.button(p["nama"], key=f"{key}_{p['id']}", width="stretch",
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
        f"<span class='{'on' if j == i else ''}'>{j + 1}. {names[k]}</span>" for j, k in enumerate(keys)) + "</div>",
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
button{{font:700 18px sans-serif;padding:12px 22px;margin:10px 0;border-radius:10px;border:0;background:#0057b8;color:#fff}}@media print{{button{{display:none}}}}</style>
</head><body><button onclick="print()">Cetak nota</button><div class="n">{nota_html_body(o)}</div>{script}</body></html>"""


def tampil_nota(o, key="nota"):
    """Pratinjau nota + tombol cetak langsung + unduh gambar/HTML."""
    body = nota_html_body(o)
    n = len(nota_lines(o))
    components.html(f"""<style>body{{margin:0;font-family:sans-serif}}
.n{{background:#fff;color:#000;width:300px;margin:6px auto;padding:14px;font:14px/1.4 "Courier New",monospace;box-shadow:0 2px 10px rgba(0,0,0,.2)}}
.c{{text-align:center}}.lr{{display:flex;justify-content:space-between;gap:8px}}.lr span:last-child{{text-align:right}}
.b{{font-weight:700}}.big{{font-size:17px}}.hr{{border-top:1px dashed #000;margin:5px 0}}
.p{{display:block;margin:8px auto;font:700 20px sans-serif;padding:14px 26px;border:0;border-radius:12px;background:#0057b8;color:#fff;cursor:pointer}}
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
