"""WEB 1 — KASIR Toko Bang Jecko.

Alur: Ambil sendiri / Diantar → (pelanggan) → pilih barang & harga → cek → bayar → nota.
Semua transaksi tersimpan ke database yang sama dengan Web 2 (Owner).
"""
import streamlit as st

from core import data, ui

ui.setup("Kasir · Toko Bang Jecko", "🛒")
ss = st.session_state
for k, v in dict(auth=False, step="mode", mode=None, cust=None, cart=[], pay=None, last=None,
                 pinbuf="", dlg=0, cari="", baru=False).items():
    ss.setdefault(k, v)

NAMES = dict(mode="Jenis", cust="Pelanggan", items="Barang", confirm="Cek", pay="Bayar", nota="Nota")


def go(step):
    ss.step = step


def reset():
    ss.update(step="mode", mode=None, cust=None, cart=[], pay=None, last=None, cari="", baru=False)


def total():
    return sum(l["harga"] * l["qty"] for l in ss.cart)


# --------------------------------------------------------------------------- LOGIN
def key_press(k):
    if k == "hapus":
        ss.pinbuf = ss.pinbuf[:-1]
    elif len(ss.pinbuf) < 6:
        ss.pinbuf += k


def login():
    ui.brand("Kasir")
    st.markdown("### Masuk kasir")
    st.caption("Tulis nama Anda, lalu ketuk PIN toko.")
    st.text_input("Nama kasir", key="kname", value=ss.get("kasir", ""), placeholder="contoh: Budi")
    n = max(4, len(ss.pinbuf))
    st.markdown("<div style='text-align:center;font-size:2.2rem;letter-spacing:.5rem'>"
                + "●" * len(ss.pinbuf) + "○" * (n - len(ss.pinbuf)) + "</div>", unsafe_allow_html=True)
    with st.container(key="keypad"):
        for row in (["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"], ["hapus", "0", "masuk"]):
            cols = st.columns(3)
            for c, k in zip(cols, row):
                if k == "masuk":
                    if c.button("Masuk", type="primary", width="stretch", key="k_ok"):
                        if not ss.get("kname", "").strip():
                            st.session_state.err = "Tulis nama kasir dulu."
                        elif ui.cek_kunci("kasir", ss.pinbuf):
                            ss.auth, ss.pinbuf, ss.err, ss.kasir = True, "", "", ss.kname.strip()
                            st.rerun()
                        else:
                            ss.pinbuf, ss.err = "", "PIN salah, coba lagi."
                        st.rerun()
                else:
                    c.button("Hapus" if k == "hapus" else k, width="stretch", key="k_" + k,
                             on_click=key_press, args=(k,))
    if ss.get("err"):
        st.error(ss.err)


# --------------------------------------------------------------------------- DIALOG HARGA
@st.dialog("Pilih harga dan jumlah", width="medium")
def dlg_pick(pid, idx=None):
    p = next((x for x in data.produk() if x["id"] == pid), None)
    if not p:
        st.error("Barang tidak ditemukan.")
        return
    line = ss.cart[idx] if idx is not None else None
    c1, c2 = st.columns([1, 2], vertical_alignment="center")
    c1.markdown(f"<div class='pimg'><img src='{ui.gambar_src(p)}'></div>", unsafe_allow_html=True)
    c2.markdown(f"### {ui.esc(p['nama'])}\nHarga biasa: **{ui.rentang(p)}**")
    opts = ui.pilihan_harga(p)
    k = f"{pid}_{ss.dlg}"
    dflt = line["harga"] if line and line["harga"] in opts else (opts[0] if len(opts) == 1 else None)
    harga = st.pills("1. Pilih harga", opts, format_func=ui.angka, default=dflt, key="h_" + k)
    lain = st.number_input("Harga lain (isi kalau harganya beda)", min_value=0, step=500,
                           value=line["harga"] if line and line["harga"] not in opts else 0, key="l_" + k)
    qty = st.number_input("2. Jumlah", min_value=1, step=1, value=line["qty"] if line else 1, key="q_" + k)
    final = int(lain) if lain else (int(harga) if harga else 0)
    ui.total_box("Subtotal", final * qty)
    b1, b2 = st.columns(2)
    if b1.button("Batal", width="stretch"):
        st.rerun()
    if b2.button("Simpan" if line else "Masukkan", type="primary", width="stretch"):
        if not final:
            st.error("Pilih harga dulu (atau isi harga lain).")
            return
        new = dict(produk_id=pid, nama=p["nama"], harga=final, qty=int(qty))
        if line:
            ss.cart[idx] = new
        else:
            same = next((l for l in ss.cart if l["produk_id"] == pid and l["harga"] == final), None)
            if same:
                same["qty"] += int(qty)
            else:
                ss.cart.append(new)
        ss.dlg += 1
        st.toast(f"{p['nama']} ×{qty} masuk")
        st.rerun()


# --------------------------------------------------------------------------- LANGKAH-LANGKAH
def step_mode():
    st.markdown("### Pesanan baru")
    st.caption("Pelanggan mau ambil sendiri atau diantar?")
    with st.container(key="bigbtn"):
        c1, c2 = st.columns(2)
        if c1.button("🏪  Ambil sendiri", width="stretch", type="primary"):
            ss.mode, ss.cust = "pickup", None
            go("items")
            st.rerun()
        c1.caption("Pembeli datang dan bawa barang sendiri")
        if c2.button("🛵  Diantar", width="stretch", type="secondary"):
            ss.mode = "delivery"
            go("cust")
            st.rerun()
        c2.caption("Barang dikirim ke rumah pelanggan")


def step_cust():
    if st.button("← Kembali"):
        go("mode")
        st.rerun()
    st.markdown("### Pilih pelanggan")
    q = st.text_input("Cari pelanggan lama (nama / no HP / alamat)", key="cari",
                      placeholder="ketik lalu tekan Enter")
    semua = data.pelanggan()
    if q.strip():
        ql = q.strip().lower()
        hasil = [c for c in semua if ql in " ".join([c.get("nama") or "", c.get("hp") or "", c.get("alamat") or ""]).lower()]
    else:
        hasil = sorted(semua, key=lambda c: c.get("dibuat") or "", reverse=True)
    if not semua:
        st.info("Belum ada data pelanggan. Tambahkan lewat form di bawah.")
    elif not hasil:
        st.warning(f"Tidak ketemu “{q}”. Tambahkan sebagai pelanggan baru di bawah.")
    else:
        st.caption("Ketuk nama pelanggan:" if q else "Pelanggan terbaru:")
        for c in hasil[:20]:
            if st.button(f"**{c['nama']}** · {c.get('hp') or '-'}  \n{c.get('alamat') or ''}", key="c_" + c["id"],
                         width="stretch"):
                ss.cust = {k: c.get(k) for k in ("id", "nama", "hp", "alamat")}
                go("confirm" if ss.cart else "items")
                st.rerun()
    st.divider()
    with st.form("baru", clear_on_submit=True):
        st.markdown("### + Pelanggan baru")
        nama = st.text_input("Nama", value=q if q and not hasil else "")
        hp = st.text_input("No HP / WA")
        alamat = st.text_area("Alamat lengkap", height=90)
        if st.form_submit_button("Simpan & pilih pelanggan ini", type="primary", width="stretch"):
            if not nama.strip() or not alamat.strip():
                st.error("Nama dan alamat wajib diisi.")
            else:
                c = data.tambah_pelanggan(nama, hp, alamat)
                ss.cust = {k: c.get(k) for k in ("id", "nama", "hp", "alamat")}
                go("confirm" if ss.cart else "items")
                st.rerun()


def cart_bar(pos):
    n = sum(l["qty"] for l in ss.cart)
    c1, c2 = st.columns([3, 2], vertical_alignment="center")
    c1.markdown(f"<div style='color:#555;font-size:16px;font-weight:600'>{n} barang dipilih</div>"
                f"<div style='font-size:30px;font-weight:800;letter-spacing:-.02em'>{ui.rp(total())}</div>",
                unsafe_allow_html=True)
    if c2.button("Lanjut →", type="primary", width="stretch", disabled=not ss.cart, key="lanjut_" + pos):
        go("confirm")
        st.rerun()


def step_items():
    c1, c2 = st.columns([1, 3], vertical_alignment="center")
    if c1.button("← Kembali"):
        go("cust" if ss.mode == "delivery" else "mode")
        st.rerun()
    c2.markdown("Diantar ke **" + ui.esc((ss.cust or {}).get("nama")) + "**" if ss.mode == "delivery"
                else "**Ambil sendiri** di toko")
    st.markdown("### Pilih barang")
    st.caption("Ketuk “+ Tambah” pada barang, lalu pilih harganya.")
    prods = data.produk(only_active=True)
    if not prods:
        st.info("Belum ada barang. Owner bisa menambahkannya di Web 2.")
        return
    qty = {}
    for l in ss.cart:
        qty[l["produk_id"]] = qty.get(l["produk_id"], 0) + l["qty"]
    pid = ui.grid_produk(prods, "p", qty)
    with st.container(key="cartbar"):
        cart_bar("bawah")
    if pid:
        dlg_pick(pid)


def step_confirm():
    if st.button("← Tambah / ganti barang"):
        go("items")
        st.rerun()
    st.markdown("### Cek pesanan")
    if ss.mode == "delivery":
        c = ss.cust or {}
        st.markdown(f"<div class='whobox'><b>Diantar ke: {ui.esc(c.get('nama'))}</b><br>{ui.esc(c.get('hp') or '')}"
                    f"<br><span style='color:#555'>{ui.esc(c.get('alamat') or '')}</span></div>", unsafe_allow_html=True)
        if st.button("Ganti pelanggan"):
            go("cust")
            st.rerun()
    else:
        st.markdown("<div class='whobox'><b>Ambil sendiri</b> di toko</div>", unsafe_allow_html=True)
    prods = {p["id"]: p for p in data.produk()}
    for i, l in enumerate(ss.cart):
        with st.container(border=True):
            a, b = st.columns([1, 4], vertical_alignment="center")
            p = prods.get(l["produk_id"])
            if p:
                a.markdown(f"<div class='pimg mini'><img src='{ui.gambar_src(p)}'></div>", unsafe_allow_html=True)
            b.markdown(f"**{ui.esc(l['nama'])}**  \n{l['qty']} × {ui.rp(l['harga'])} = **{ui.rp(l['qty'] * l['harga'])}**")
            with st.container(key=f"duo_{i}"):
                x, y = st.columns(2)
            if x.button("Ubah", key=f"u{i}", width="stretch"):
                dlg_pick(l["produk_id"], i)
            if y.button("Hapus", key=f"d{i}", width="stretch"):
                ss.cart.pop(i)
                st.rerun()
    if st.button("+ Tambah barang yang lupa", width="stretch"):
        go("items")
        st.rerun()
    ui.total_box("TOTAL", total())
    if st.button("OKE, LANJUT BAYAR →", type="primary", width="stretch", disabled=not ss.cart):
        go("pay")
        st.rerun()


def step_pay():
    if st.button("← Kembali ke cek pesanan"):
        go("confirm")
        st.rerun()
    st.markdown("### Bayar pakai apa?")
    t = total()
    ui.total_box("Total bayar", t)
    with st.container(key="bigbtn"):
        c1, c2 = st.columns(2)
        if c1.button("💵  Cash", width="stretch", type="primary" if ss.pay == "cash" else "secondary"):
            ss.pay = "cash"
            st.rerun()
        if c2.button("📱  QRIS", width="stretch", type="primary" if ss.pay == "qris" else "secondary"):
            ss.pay = "qris"
            st.rerun()
    diterima = 0
    if ss.pay == "cash":
        st.markdown("**Uang yang diterima** (kosongkan kalau uang pas)")
        qs = [(t, "Uang pas")] + [(v, ui.rp(v)) for v in (50000, 100000, 200000) if v > t]
        with st.container(key="duo"):
            for i in range(0, len(qs), 2):
                cols = st.columns(2)
                for c, (v, lbl) in zip(cols, qs[i:i + 2]):
                    if c.button(lbl, width="stretch", key=f"cq{v}"):
                        ss.cashin = v
        diterima = st.number_input("Uang diterima (Rp)", min_value=0, step=1000, key="cashin")
        if diterima and diterima < t:
            st.error(f"Uang kurang {ui.rp(t - diterima)}")
        else:
            ui.total_box("Kembalian", (diterima - t) if diterima else 0)
    elif ss.pay == "qris":
        st.info("Minta pelanggan scan **QRIS cetak** yang ada di toko. Pastikan uang sudah masuk, baru tekan Selesai.")
    if st.button("✅ SELESAI & BUAT NOTA", type="primary", width="stretch", disabled=not ss.pay or (diterima and diterima < t)):
        try:
            ss.last = data.simpan_penjualan(ss.mode, ss.cust if ss.mode == "delivery" else None, ss.cart,
                                            ss.pay, diterima if ss.pay == "cash" else t, ss.get("kasir", ""))
        except Exception as e:
            st.error(f"Gagal menyimpan, periksa internet lalu tekan lagi. ({e})")
            return
        ss.pop("cashin", None)
        ss.update(cart=[], pay=None, step="nota")
        st.rerun()


def step_nota():
    st.markdown("<div class='okbox'>✓ Transaksi tersimpan<div style='font-size:17px;font-weight:600;margin-top:4px'>"
                "Sudah masuk ke pembukuan owner. Berikan nota ke pelanggan.</div></div>", unsafe_allow_html=True)
    ui.tampil_nota(ss.last)
    st.divider()
    if st.button("➕ TRANSAKSI BARU", type="primary", width="stretch"):
        reset()
        st.rerun()


# --------------------------------------------------------------------------- MAIN
if not ss.auth:
    login()
    st.stop()

ui.brand(f"Kasir: {ss.get('kasir', '')}")
if st.button("Keluar", key="keluar"):
    ss.auth = False
    reset()
    st.rerun()
if ss.step != "mode":
    keys = ["mode", "cust", "items", "confirm", "pay", "nota"] if ss.mode == "delivery" else ["mode", "items", "confirm", "pay", "nota"]
    ui.steps(keys, ss.step, NAMES)
{"mode": step_mode, "cust": step_cust, "items": step_items, "confirm": step_confirm,
 "pay": step_pay, "nota": step_nota}.get(ss.step, step_mode)()
