"""WEB 2 — OWNER Toko Bang Jecko.

Hanya untuk pemilik: dashboard grafik bulanan, pembukuan harian, kulakan (belanja stok),
biaya operasional, stok, produk & harga, data pelanggan, unduh CSV/Excel, pengaturan.
Semua transaksi dari Web 1 (Kasir) otomatis muncul di sini.
"""
import base64
import io

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import data, laporan as L, ui

ui.setup("Owner · Toko Bang Jecko", "📊", layout="wide")
ss = st.session_state
ss.setdefault("owner", False)
ss.setdefault("keranjang", [])
ss.setdefault("kdlg", 0)

BIRU, ORANYE, HIJAU, MERAH, ABU = "#1A1A1A", "#BDBDBD", "#166B3F", "#B42318", "#8A8A8A"
KAT_BIAYA = ["Listrik", "Bensin / transport", "Gaji karyawan", "Sewa tempat", "Air / PDAM", "Perawatan & perbaikan",
             "Pulsa / internet", "Lainnya"]


def rp(n):
    return ui.rp(n)


def pilih_bulan(key):
    opts = L.daftar_bulan(24)
    y, m = st.selectbox("Bulan", opts, format_func=lambda t: L.nama_bulan(*t), key=key)
    return y, m


def tabel_rp(df: pd.DataFrame, kolom_rp: list[str], **kw):
    cfg = {c: st.column_config.NumberColumn(c, format="localized") for c in kolom_rp}
    st.dataframe(df, column_config=cfg, hide_index=kw.pop("hide_index", True), width="stretch", **kw)


def csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False, sep=";").encode("utf-8-sig")


def gaya_plot(fig, h=360):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=1.12),
                      plot_bgcolor="white", paper_bgcolor="white", font=dict(size=15, family="Plus Jakarta Sans, Inter, sans-serif", color="#1A1A1A"), hovermode="x unified",
                      yaxis=dict(gridcolor="#EEEEEE", tickformat=",.0f"), separators=",.")
    return fig


# =========================================================================== LOGIN
def login():
    ui.brand("Owner")
    st.markdown("### Masuk owner")
    with st.form("login"):
        pw = st.text_input("Password owner", type="password")
        if st.form_submit_button("Masuk", type="primary", width="stretch"):
            if ui.cek_kunci("owner", pw):
                ss.owner = True
                st.rerun()
            st.error("Password salah.")
    if ui.kunci_masih_bawaan("owner"):
        st.caption("Password awal: owner123 — segera ganti di menu Pengaturan.")


# =========================================================================== RINGKASAN
def hal_ringkasan():
    ui.brand("Ringkasan bulanan")
    y, m = pilih_bulan("rb")
    d1, d2 = L.bulan_range(y, m)
    D = L.ambil(d1, d2)
    R = L.ringkas(D)
    py, pm = (y, m - 1) if m > 1 else (y - 1, 12)
    P = L.ringkas(L.ambil(*L.bulan_range(py, pm)))
    def dl(k):
        if not P[k] and not R[k]:
            return None
        v = R[k] - P[k]
        return ("-" if v < 0 else "+") + rp(abs(v))

    tanpa = [p["nama"] for p in data.produk() if p["aktif"] and not p["harga_modal"]]
    if tanpa:
        st.warning(f"{len(tanpa)} barang belum punya harga modal, jadi laba bisa terlihat terlalu besar: "
                   + ", ".join(tanpa[:6]) + ("…" if len(tanpa) > 6 else "")
                   + ". Isi lewat menu Kulakan.")
    stk = L.stok()
    tipis = stk[(stk["Sisa stok"] <= 5) & (stk["Masuk (kulakan)"] + stk["Stok awal"] > 0)] if len(stk) else stk
    if len(tipis):
        st.error("Stok menipis: " + ", ".join(f"{r['Barang']} (sisa {r['Sisa stok']})" for _, r in tipis.head(6).iterrows()))

    st.markdown(f"### {L.nama_bulan(y, m)}")
    st.caption("Angka kecil di bawah = selisih dibanding bulan sebelumnya.")
    c = st.columns(4)
    c[0].metric("Pemasukan", rp(R["pemasukan"]), dl("pemasukan"), border=True)
    c[1].metric("Laba kotor", rp(R["laba_kotor"]), dl("laba_kotor"), border=True,
                help="Pemasukan dikurangi modal barang yang terjual (HPP).")
    c[2].metric("Laba bersih", rp(R["laba_bersih"]), dl("laba_bersih"), border=True,
                help="Laba kotor dikurangi biaya operasional (listrik, bensin, gaji, dll).")
    c[3].metric("Pengeluaran", rp(R["pengeluaran"]), dl("pengeluaran"), delta_color="inverse", border=True,
                help="Belanja kulakan + biaya operasional.")

    H = L.harian(D, d1, min(d2, L.hari_ini()) if d1 <= L.hari_ini() else d2)
    st.markdown("#### Penjualan dan laba per hari")
    x = [s[8:] for s in H.index]
    fig = go.Figure()
    fig.add_bar(x=x, y=H["Pemasukan"], name="Pemasukan", marker_color=BIRU)
    fig.add_bar(x=x, y=H["Kulakan"] + H["Biaya operasional"], name="Pengeluaran", marker_color=ORANYE)
    fig.add_scatter(x=x, y=H["Laba kotor"], name="Laba kotor", mode="lines+markers", line=dict(color=HIJAU, width=3))
    fig.update_xaxes(title="Tanggal", dtick=1 if len(x) <= 16 else 2)
    st.plotly_chart(gaya_plot(fig), width="stretch")

    st.markdown("#### Rincian keuangan bulan ini")
    c = st.columns(4)
    c[0].metric("HPP (modal terjual)", rp(R["hpp"]), border=True, help="Harga modal dari semua barang yang terjual.")
    c[1].metric("Belanja kulakan", rp(R["kulakan"]), border=True)
    c[2].metric("Biaya operasional", rp(R["biaya"]), border=True)
    c[3].metric("Arus kas", rp(R["arus_kas"]), border=True, help="Uang masuk dikurangi semua uang keluar (kulakan + biaya).")
    c = st.columns(4)
    c[0].metric("Jumlah nota", R["nota"], border=True)
    c[1].metric("Rata-rata per nota", rp(R["pemasukan"] / R["nota"]) if R["nota"] else "Rp 0", border=True)
    c[2].metric("Margin laba kotor", f"{R['margin']:.1f}%", border=True)
    c[3].metric("Antar / ambil", f"{R['antar']} / {R['ambil']}", border=True)

    st.markdown("#### Perkembangan 12 bulan terakhir")
    B = L.per_bulan(12)
    fig = go.Figure()
    fig.add_bar(x=B["Bulan"], y=B["pemasukan"], name="Pemasukan", marker_color=BIRU)
    fig.add_bar(x=B["Bulan"], y=B["pengeluaran"], name="Pengeluaran (kulakan + biaya)", marker_color=ORANYE)
    fig.add_scatter(x=B["Bulan"], y=B["laba_kotor"], name="Laba kotor", mode="lines+markers", line=dict(color=ABU, width=2, dash="dot"))
    fig.add_scatter(x=B["Bulan"], y=B["laba_bersih"], name="Laba bersih", mode="lines+markers", line=dict(color=HIJAU, width=3))
    st.plotly_chart(gaya_plot(fig, 380), width="stretch")

    a, b = st.columns([3, 2])
    with a:
        st.markdown("#### Barang paling laku (rupiah)")
        PP = L.per_produk(D).head(12)
        if len(PP):
            fig = go.Figure()
            fig.add_bar(y=PP["Barang"], x=PP["Pemasukan"], name="Pemasukan", orientation="h", marker_color=BIRU)
            fig.add_bar(y=PP["Barang"], x=PP["Laba kotor"], name="Laba kotor", orientation="h", marker_color=HIJAU)
            fig.update_yaxes(autorange="reversed")
            g = gaya_plot(fig, 60 + 34 * len(PP))
            g.update_layout(hovermode="y unified", xaxis=dict(tickformat=",.0f", gridcolor="#EEEEEE"))
            st.plotly_chart(g, width="stretch")
        else:
            st.info("Belum ada penjualan bulan ini.")
    with b:
        st.markdown("#### Cara bayar")
        if R["nota"]:
            fig = go.Figure(go.Pie(labels=["Cash", "QRIS"], values=[R["cash"], R["qris"]], hole=.55,
                                   marker_colors=["#1A1A1A", "#BDBDBD"], textinfo="label+percent"))
            st.plotly_chart(gaya_plot(fig, 260), width="stretch")
            fig = go.Figure(go.Pie(labels=["Diantar", "Ambil sendiri"], values=[R["antar"], R["ambil"]], hole=.55,
                                   marker_colors=["#1A1A1A", "#BDBDBD"], textinfo="label+percent"))
            st.markdown("#### Jenis pesanan")
            st.plotly_chart(gaya_plot(fig, 260), width="stretch")
        else:
            st.info("Belum ada data.")
    if len(PP := L.per_produk(D)):
        st.markdown("#### Rincian per barang")
        tabel_rp(PP, ["Pemasukan", "HPP", "Laba kotor"])


# =========================================================================== PEMBUKUAN HARIAN
@st.dialog("Nota", width="medium")
def dlg_nota(o):
    ui.tampil_nota(o, key="dn_" + o["id"])


def hal_harian():
    ui.brand("Pembukuan harian")
    tgl = st.date_input("Tanggal", value=data.now().date(), format="DD/MM/YYYY", key="htgl")
    t = tgl.isoformat()
    D = L.ambil(t, t)
    R = L.ringkas(D)
    st.markdown(f"### {L.tgl_indo(t)}")
    c = st.columns(4)
    c[0].metric("Pemasukan", rp(R["pemasukan"]), border=True)
    c[1].metric("Laba kotor", rp(R["laba_kotor"]), border=True)
    c[2].metric("Laba bersih", rp(R["laba_bersih"]), border=True)
    c[3].metric("Jumlah nota", R["nota"], border=True)
    c = st.columns(4)
    c[0].metric("Cash", rp(R["cash"]), border=True)
    c[1].metric("QRIS", rp(R["qris"]), border=True)
    c[2].metric("Kulakan", rp(R["kulakan"]), border=True)
    c[3].metric("Biaya operasional", rp(R["biaya"]), border=True)

    t1, t2, t3 = st.tabs([f"Penjualan ({R['nota']})", f"Kulakan ({len(D['kulakan'])})", f"Biaya ({len(D['biaya'])})"])
    with t1:
        pj, it = D["penjualan"], D["item"]
        if not len(pj):
            st.info("Belum ada penjualan pada tanggal ini.")
        for _, o in pj.sort_values("waktu", ascending=False).iterrows():
            items = it[it["penjualan_id"] == o["id"]]
            siapa = o["pelanggan_nama"] if o["jenis"] == "delivery" else "Ambil sendiri"
            with st.expander(f"{o['jam']} · {siapa} · {rp(o['total'])} · {'Cash' if o['bayar'] == 'cash' else 'QRIS'} · {o['no_nota']}"):
                if o["jenis"] == "delivery":
                    st.write(f"Diantar ke **{o['pelanggan_nama']}** · {o['pelanggan_hp'] or '-'} · {o['pelanggan_alamat'] or ''}")
                st.caption(f"Kasir: {o['kasir'] or '-'}")
                show = items[["nama", "qty", "harga", "subtotal", "hpp", "laba"]].rename(columns={
                    "nama": "Barang", "qty": "Jumlah", "harga": "Harga", "subtotal": "Subtotal", "hpp": "Modal", "laba": "Laba"})
                tabel_rp(show, ["Harga", "Subtotal", "Modal", "Laba"])
                a, b, c2 = st.columns([2, 2, 3])
                if a.button("Lihat / cetak nota", key="vn" + o["id"], width="stretch"):
                    od = o.to_dict()
                    od["items"] = items.to_dict("records")
                    dlg_nota(od)
                yakin = c2.checkbox("Saya yakin ingin menghapus nota ini", key="cf" + o["id"])
                if b.button("Hapus nota", key="hn" + o["id"], width="stretch", disabled=not yakin):
                    data.hapus_penjualan(o["id"])
                    st.toast("Nota dihapus")
                    st.rerun()
    with t2:
        if len(D["kulakan"]):
            for _, k in D["kulakan"].iterrows():
                st.markdown(f"**{k['pemasok'] or 'Kulakan'}** · {rp(k['total'])}")
                ki = D["kulakan_item"][D["kulakan_item"]["kulakan_id"] == k["id"]]
                tabel_rp(ki[["nama", "qty", "harga", "subtotal"]].rename(columns={"nama": "Barang", "qty": "Jumlah", "harga": "Harga beli", "subtotal": "Subtotal"}), ["Harga beli", "Subtotal"])
        else:
            st.info("Tidak ada kulakan pada tanggal ini.")
    with t3:
        if len(D["biaya"]):
            tabel_rp(D["biaya"][["kategori", "keterangan", "jumlah"]].rename(columns={"kategori": "Jenis", "keterangan": "Keterangan", "jumlah": "Jumlah"}), ["Jumlah"])
        else:
            st.info("Tidak ada biaya operasional pada tanggal ini.")

    st.divider()
    st.markdown(f"### Akumulasi harian — {L.nama_bulan(tgl.year, tgl.month)}")
    d1, d2 = L.bulan_range(tgl.year, tgl.month)
    H = L.harian(L.ambil(d1, d2), d1, d2)
    H = H[H.index <= max(t, L.hari_ini())] if d2 >= L.hari_ini() else H
    tot = H.sum().to_frame().T
    tot.index = ["TOTAL"]
    show = pd.concat([H, tot]).reset_index().rename(columns={"index": "Tanggal"})
    tabel_rp(show, [c for c in show.columns if c not in ("Tanggal", "Jumlah nota")], height=420)
    st.download_button("⬇️ Unduh akumulasi harian (CSV)", csv_bytes(show),
                       f"akumulasi-harian-{d1[:7]}.csv", "text/csv")


# =========================================================================== KULAKAN
@st.dialog("Tambah ke kulakan", width="medium")
def dlg_kulakan(pid):
    p = next(x for x in data.produk() if x["id"] == pid)
    a, b = st.columns([1, 2], vertical_alignment="center")
    a.markdown(f"<div class='pimg'><img src='{ui.gambar_src(p)}'></div>", unsafe_allow_html=True)
    b.markdown(f"### {ui.esc(p['nama'])}\nHarga modal terakhir: **{rp(p['harga_modal'])}**")
    k = f"{pid}_{ss.kdlg}"
    qty = st.number_input("Jumlah dibeli", min_value=1, step=1, value=1, key="kq" + k)
    cara = st.radio("Isi harga", ["Harga per barang", "Total harga semuanya"], horizontal=True, key="kc" + k)
    if cara == "Harga per barang":
        harga = st.number_input("Harga beli per barang (Rp)", min_value=0, step=500, value=p["harga_modal"], key="kh" + k)
    else:
        tot = st.number_input("Total harga (Rp)", min_value=0, step=1000, key="kt" + k)
        harga = round(tot / qty) if qty else 0
        st.caption(f"Harga per barang ≈ {rp(harga)}")
    ui.total_box("Subtotal", harga * qty)
    x, y = st.columns(2)
    if x.button("Batal", width="stretch"):
        st.rerun()
    if y.button("Masukkan", type="primary", width="stretch", disabled=not harga):
        ss.keranjang.append(dict(produk_id=pid, nama=p["nama"], qty=int(qty), harga=int(harga)))
        ss.kdlg += 1
        st.rerun()


def hal_kulakan():
    ui.brand("Kulakan (belanja stok)")
    t1, t2 = st.tabs(["Catat kulakan", "Riwayat kulakan"])
    with t1:
        a, b = st.columns(2)
        tgl = a.date_input("Tanggal kulakan", value=data.now().date(), format="DD/MM/YYYY", key="ktgl")
        pemasok = b.text_input("Beli dari (agen / pemasok)", key="kpem", placeholder="contoh: Agen Aqua Pak Slamet")
        if ss.keranjang:
            with st.container(border=True):
                st.markdown("#### Daftar kulakan")
                for i, l in enumerate(ss.keranjang):
                    x, y = st.columns([5, 1], vertical_alignment="center")
                    x.write(f"**{l['nama']}** — {l['qty']} × {rp(l['harga'])} = **{rp(l['qty'] * l['harga'])}**")
                    if y.button("Hapus", key=f"kd{i}"):
                        ss.keranjang.pop(i)
                        st.rerun()
                tot = sum(l["qty"] * l["harga"] for l in ss.keranjang)
                ui.total_box("Total kulakan", tot)
                upd = st.checkbox("Jadikan harga beli ini sebagai harga modal terbaru", value=True)
                catatan = st.text_input("Catatan (opsional)")
                if st.button("💾 Simpan kulakan", type="primary", width="stretch"):
                    data.simpan_kulakan(tgl.isoformat(), pemasok, catatan, ss.keranjang, upd)
                    ss.keranjang = []
                    st.toast("Kulakan tersimpan")
                    st.rerun()
        st.caption("Ketuk nama barang yang dibeli, lalu isi jumlah dan harganya.")
        q = {}
        for l in ss.keranjang:
            q[l["produk_id"]] = q.get(l["produk_id"], 0) + l["qty"]
        pid = ui.grid_produk(data.produk(), "kul", q, info=lambda p: f"Modal {rp(p['harga_modal'])}")
        if pid:
            dlg_kulakan(pid)
    with t2:
        y, m = pilih_bulan("kb")
        d1, d2 = L.bulan_range(y, m)
        K, KI = pd.DataFrame(data.kulakan(d1, d2)), pd.DataFrame(data.kulakan_item(d1, d2))
        if not len(K):
            st.info("Belum ada kulakan bulan ini.")
            return
        st.metric("Total kulakan bulan ini", rp(K["total"].sum()))
        for _, k in K.iterrows():
            with st.expander(f"{k['tanggal'][8:]}/{k['tanggal'][5:7]} · {k['pemasok'] or 'Kulakan'} · {rp(k['total'])}"):
                ki = KI[KI["kulakan_id"] == k["id"]]
                tabel_rp(ki[["nama", "qty", "harga", "subtotal"]].rename(columns={"nama": "Barang", "qty": "Jumlah", "harga": "Harga beli", "subtotal": "Subtotal"}), ["Harga beli", "Subtotal"])
                if k.get("catatan"):
                    st.caption(k["catatan"])
                yakin = st.checkbox("Saya yakin menghapus kulakan ini", key="kx" + k["id"])
                if st.button("Hapus kulakan", key="kh" + k["id"], disabled=not yakin):
                    data.hapus_kulakan(k["id"])
                    st.rerun()
        st.markdown("#### Total per barang")
        g = KI.groupby("nama").agg(Jumlah=("qty", "sum"), Total=("subtotal", "sum")).reset_index().rename(columns={"nama": "Barang"})
        tabel_rp(g.sort_values("Total", ascending=False), ["Total"])


# =========================================================================== BIAYA
def hal_biaya():
    ui.brand("Biaya operasional")
    st.caption("Catat pengeluaran di luar kulakan: listrik, bensin, gaji, sewa, dll. Ini mengurangi laba bersih.")
    with st.form("biaya", clear_on_submit=True):
        a, b, c = st.columns(3)
        tgl = a.date_input("Tanggal", value=data.now().date(), format="DD/MM/YYYY")
        kat = b.selectbox("Jenis biaya", KAT_BIAYA)
        jml = c.number_input("Jumlah (Rp)", min_value=0, step=1000)
        ket = st.text_input("Keterangan (opsional)", placeholder="contoh: token listrik 100rb")
        if st.form_submit_button("Simpan biaya", type="primary"):
            if jml <= 0:
                st.error("Isi jumlahnya.")
            else:
                data.store().insert("biaya", [dict(id=data.new_id(), tanggal=tgl.isoformat(), kategori=kat,
                                                   keterangan=ket, jumlah=jml, waktu=data.now().isoformat())])
                data.refresh()
                st.toast("Biaya tersimpan")
                st.rerun()
    y, m = pilih_bulan("bb")
    d1, d2 = L.bulan_range(y, m)
    B = pd.DataFrame(data.biaya(d1, d2))
    if not len(B):
        st.info("Belum ada biaya bulan ini.")
        return
    a, b = st.columns([3, 2])
    with a:
        st.metric("Total biaya bulan ini", rp(B["jumlah"].sum()))
        for _, r in B.iterrows():
            x, y2 = st.columns([4, 1], vertical_alignment="center")
            x.write(f"{r['tanggal'][8:]}/{r['tanggal'][5:7]} · **{r['kategori']}** · {rp(r['jumlah'])}  {('— ' + r['keterangan']) if r.get('keterangan') else ''}")
            if y2.button("Hapus", key="bx" + r["id"], width="stretch"):
                data.store().delete("biaya", "id", r["id"])
                data.refresh()
                st.rerun()
    with b:
        g = B.groupby("kategori")["jumlah"].sum().sort_values()
        fig = go.Figure(go.Bar(x=g.values, y=g.index, orientation="h", marker_color=ORANYE))
        st.plotly_chart(gaya_plot(fig, 80 + 40 * len(g)), width="stretch")


# =========================================================================== STOK
def hal_stok():
    ui.brand("Stok barang")
    st.caption("Sisa stok = stok awal + masuk (kulakan) − keluar (terjual dari kasir). "
               "Stok awal bisa diisi di menu Produk & Harga.")
    S = L.stok()
    if not len(S):
        st.info("Belum ada barang.")
        return
    c = st.columns(3)
    c[0].metric("Nilai stok (harga modal)", rp(S["Nilai stok"].sum()), border=True)
    c[1].metric("Barang stok menipis (≤ 5)", int((S["Sisa stok"] <= 5).sum()), border=True)
    c[2].metric("Barang stok minus", int((S["Sisa stok"] < 0).sum()), border=True,
                help="Minus artinya terjual lebih banyak dari yang tercatat masuk. Isi stok awal atau catat kulakan.")
    S = S.drop(columns=["id"])
    S.insert(0, "Status", ["⛔ Minus" if v < 0 else "⚠️ Menipis" if v <= 5 else "✅ Aman" for v in S["Sisa stok"]])
    tabel_rp(S, ["Harga modal", "Nilai stok"], height=600)
    st.download_button("⬇️ Unduh stok (CSV)", csv_bytes(S), "stok.csv", "text/csv")


# =========================================================================== PRODUK & HARGA
def foto_ke_datauri(f) -> str:
    from PIL import Image
    img = Image.open(f).convert("RGB")
    img.thumbnail((240, 240))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def hal_produk():
    ui.brand("Produk & harga")
    prods = data.produk()
    st.markdown("#### Ubah harga sekaligus")
    a, b, c, d = st.columns([2, 2, 1, 1], vertical_alignment="bottom")
    kats = sorted({p["kategori"] for p in prods} | set(ui.KATEGORI), key=lambda k: (k not in ui.KATEGORI, ui.KATEGORI.index(k) if k in ui.KATEGORI else 0, k))
    kat = a.selectbox("Barang", ["Semua barang"] + kats, key="bulk_k")
    amt = b.number_input("Sebesar (Rp)", min_value=0, step=500, key="bulk_a")
    for col, arah, lbl in ((c, 1, "Naikkan"), (d, -1, "Turunkan")):
        if col.button(lbl, width="stretch", disabled=not amt):
            n = 0
            for p in prods:
                if kat != "Semua barang" and p["kategori"] != kat:
                    continue
                data.store().update("produk", "id", p["id"], {"harga_min": max(0, p["harga_min"] + arah * amt),
                                                              "harga_max": max(0, p["harga_max"] + arah * amt)})
                n += 1
            data.refresh()
            st.toast(f"Harga jual {n} barang {'naik' if arah > 0 else 'turun'} {rp(amt)}")
            st.rerun()

    st.markdown("#### Daftar barang")
    st.caption("Ubah langsung di tabel (ketuk sel), lalu tekan **Simpan perubahan**. Hilangkan centang “Tampil di kasir” "
               "untuk menyembunyikan barang tanpa menghapusnya.")
    df = pd.DataFrame([{"id": p["id"], "Gambar": ui.gambar_src(p), "Nama barang": p["nama"], "Kelompok": p["kategori"],
                        "Gambar bawaan": p["ikon"], "Harga jual terendah": p["harga_min"],
                        "Harga jual tertinggi": p["harga_max"], "Harga modal": p["harga_modal"],
                        "Stok awal": p["stok_awal"], "Tampil di kasir": p["aktif"], "Urutan": p["urut"] or 0} for p in prods])
    if len(df):
        ed = st.data_editor(
            df, hide_index=True, width="stretch", height=min(900, 40 + 36 * len(df)), key="ped",
            disabled=["id", "Gambar"], column_order=[c for c in df.columns if c != "id"],
            column_config={
                "Gambar": st.column_config.ImageColumn("Gambar", width="small"),
                "Kelompok": st.column_config.SelectboxColumn(options=kats, required=True),
                "Gambar bawaan": st.column_config.SelectboxColumn(options=list(ui.IKON), required=True,
                                                                  help=", ".join(f"{k} = {v}" for k, v in ui.IKON.items())),
                **{c: st.column_config.NumberColumn(c, min_value=0, step=500, format="localized")
                   for c in ("Harga jual terendah", "Harga jual tertinggi", "Harga modal")},
                "Stok awal": st.column_config.NumberColumn(step=1),
                "Urutan": st.column_config.NumberColumn(step=1),
            })
        if st.button("💾 Simpan perubahan", type="primary"):
            orig = df.set_index("id")
            n = 0
            for _, r in ed.iterrows():
                o = orig.loc[r["id"]]
                if any(r[c] != o[c] for c in df.columns if c not in ("id", "Gambar")):
                    lo, hi = int(r["Harga jual terendah"] or 0), int(r["Harga jual tertinggi"] or 0) or int(r["Harga jual terendah"] or 0)
                    data.store().update("produk", "id", r["id"], dict(
                        nama=str(r["Nama barang"]).strip(), kategori=r["Kelompok"], ikon=r["Gambar bawaan"],
                        harga_min=min(lo, hi), harga_max=max(lo, hi), harga_modal=int(r["Harga modal"] or 0),
                        stok_awal=int(r["Stok awal"] or 0), aktif=bool(r["Tampil di kasir"]), urut=int(r["Urutan"] or 0)))
                    n += 1
            data.refresh()
            st.toast(f"{n} barang diperbarui")
            st.rerun()

    a, b = st.columns(2)
    with a, st.container(border=True):
        st.markdown("#### + Tambah barang baru")
        with st.form("tambah", clear_on_submit=True):
            nama = st.text_input("Nama barang", placeholder="contoh: Aqua 1500ml dus")
            x, y = st.columns(2)
            katb = x.selectbox("Kelompok", kats)
            katbaru = y.text_input("…atau kelompok baru", placeholder="kosongkan kalau tidak perlu")
            ikon = st.selectbox("Gambar bawaan", list(ui.IKON), format_func=lambda k: ui.IKON[k])
            x, y, z = st.columns(3)
            lo = x.number_input("Harga jual terendah", min_value=0, step=500)
            hi = y.number_input("Harga jual tertinggi", min_value=0, step=500, help="Kosongkan (0) kalau harganya tetap")
            modal = z.number_input("Harga modal (kulakan)", min_value=0, step=500)
            stok0 = st.number_input("Stok awal", min_value=0, step=1)
            foto = st.file_uploader("Foto barang (opsional)", type=["jpg", "jpeg", "png", "webp"])
            if st.form_submit_button("Tambah barang", type="primary"):
                if not nama.strip() or not lo:
                    st.error("Isi nama dan harga jual terendah.")
                else:
                    hi = hi or lo
                    data.store().insert("produk", [dict(
                        id=data.new_id(), nama=nama.strip(), kategori=katbaru.strip() or katb, ikon=ikon,
                        harga_min=min(lo, hi), harga_max=max(lo, hi), harga_modal=modal, stok_awal=stok0,
                        foto=foto_ke_datauri(foto) if foto else None, aktif=True,
                        urut=max([p["urut"] or 0 for p in prods] or [0]) + 1)])
                    data.refresh()
                    st.toast(f"{nama} ditambahkan")
                    st.rerun()
    with b, st.container(border=True):
        st.markdown("#### Foto barang")
        st.caption("Ganti gambar bawaan dengan foto asli barangmu.")
        if prods:
            pid = st.selectbox("Pilih barang", [p["id"] for p in prods],
                               format_func=lambda i: next(p["nama"] for p in prods if p["id"] == i), key="fpid")
            p = next(x for x in prods if x["id"] == pid)
            st.markdown(f"<div class='pimg'><img src='{ui.gambar_src(p)}'></div>", unsafe_allow_html=True)
            f = st.file_uploader("Unggah foto", type=["jpg", "jpeg", "png", "webp"], key="fup_" + pid)
            x, y = st.columns(2)
            if x.button("Pakai foto ini", disabled=not f, width="stretch"):
                data.store().update("produk", "id", pid, {"foto": foto_ke_datauri(f)})
                data.refresh()
                st.rerun()
            if y.button("Kembali ke gambar bawaan", disabled=not p.get("foto"), width="stretch"):
                data.store().update("produk", "id", pid, {"foto": None})
                data.refresh()
                st.rerun()
        st.markdown("#### Hapus barang")
        if prods:
            hid = st.selectbox("Barang yang dihapus", [p["id"] for p in prods],
                               format_func=lambda i: next(p["nama"] for p in prods if p["id"] == i), key="hpid")
            yakin = st.checkbox("Saya yakin. (Riwayat penjualannya tetap tersimpan.)", key="hpy")
            if st.button("Hapus barang", disabled=not yakin):
                data.store().delete("produk", "id", hid)
                data.refresh()
                st.rerun()


# =========================================================================== PELANGGAN
def hal_pelanggan():
    ui.brand("Data pelanggan")
    P = pd.DataFrame(data.pelanggan())
    J = pd.DataFrame(data.penjualan("2000-01-01", "2999-12-31"))
    if not len(P):
        st.info("Belum ada pelanggan. Pelanggan otomatis tersimpan saat kasir membuat pesanan antar.")
    else:
        if len(J):
            J = J[J["pelanggan_id"].fillna("") != ""]
            g = J.groupby("pelanggan_id").agg(n=("id", "count"), tot=("total", "sum"), akhir=("tanggal", "max"))
        else:
            g = pd.DataFrame(columns=["n", "tot", "akhir"])
        df = pd.DataFrame({"id": P["id"], "Nama": P["nama"], "No HP / WA": P["hp"].fillna(""), "Alamat": P["alamat"].fillna(""),
                           "Jumlah pesanan": P["id"].map(g["n"]).fillna(0).astype(int),
                           "Total belanja": P["id"].map(g["tot"]).fillna(0).astype(int),
                           "Terakhir pesan": P["id"].map(g["akhir"]).fillna("-")})
        c = st.columns(3)
        c[0].metric("Jumlah pelanggan", len(df), border=True)
        batas = (data.now().date() - pd.Timedelta(days=30)).isoformat()
        c[1].metric("Pelanggan aktif 30 hari", int(sum(1 for v in df["Terakhir pesan"] if v != "-" and v >= batas)), border=True)
        c[2].metric("Total belanja semua pelanggan", rp(df["Total belanja"].sum()), border=True)
        q = st.text_input("Cari", placeholder="nama, no HP, atau alamat")
        view = df[df[["Nama", "No HP / WA", "Alamat"]].astype(str).apply(lambda r: q.lower() in " ".join(r).lower(), axis=1)] if q else df
        view = view.sort_values("Total belanja", ascending=False)
        ed = st.data_editor(view, hide_index=True, width="stretch", key="pel_ed",
                            disabled=["id", "Jumlah pesanan", "Total belanja", "Terakhir pesan"],
                            column_order=[c for c in view.columns if c != "id"],
                            column_config={"Total belanja": st.column_config.NumberColumn(format="localized"),
                                           "Alamat": st.column_config.TextColumn(width="large")})
        x, y = st.columns(2)
        if x.button("💾 Simpan perubahan data pelanggan", type="primary"):
            orig = view.set_index("id")
            for _, r in ed.iterrows():
                o = orig.loc[r["id"]]
                if (r["Nama"], r["No HP / WA"], r["Alamat"]) != (o["Nama"], o["No HP / WA"], o["Alamat"]):
                    data.store().update("pelanggan", "id", r["id"], dict(nama=r["Nama"], hp=r["No HP / WA"], alamat=r["Alamat"]))
            data.refresh()
            st.toast("Data pelanggan disimpan")
            st.rerun()
        y.download_button("⬇️ Unduh data pelanggan (CSV)", csv_bytes(df.drop(columns=["id"])), "pelanggan.csv", "text/csv")

        st.markdown("#### Riwayat pesanan pelanggan")
        pid = st.selectbox("Pilih pelanggan", df["id"], format_func=lambda i: df.set_index("id").loc[i, "Nama"], key="rp_id")
        if len(J) and pid in set(J["pelanggan_id"]):
            h = J[J["pelanggan_id"] == pid].sort_values("waktu", ascending=False)
            tabel_rp(h[["tanggal", "jam", "no_nota", "total", "bayar"]].rename(columns={
                "tanggal": "Tanggal", "jam": "Jam", "no_nota": "No nota", "total": "Total", "bayar": "Bayar"}), ["Total"])
        else:
            st.caption("Belum ada pesanan.")
        with st.expander("Hapus pelanggan"):
            yakin = st.checkbox("Saya yakin menghapus pelanggan yang dipilih di atas", key="pdel")
            if st.button("Hapus pelanggan", disabled=not yakin):
                data.store().delete("pelanggan", "id", pid)
                data.refresh()
                st.rerun()
    with st.expander("+ Tambah pelanggan"):
        with st.form("pelbaru", clear_on_submit=True):
            n = st.text_input("Nama")
            h = st.text_input("No HP / WA")
            a = st.text_area("Alamat")
            if st.form_submit_button("Simpan", type="primary"):
                if n.strip() and a.strip():
                    data.tambah_pelanggan(n, h, a)
                    st.rerun()
                st.error("Nama dan alamat wajib diisi.")


# =========================================================================== UNDUH
def hal_unduh():
    ui.brand("Unduh data (CSV / Excel)")
    y, m = pilih_bulan("ub")
    d1, d2 = L.bulan_range(y, m)
    D = L.ambil(d1, d2)
    pj, it = D["penjualan"], D["item"]
    nota = pj[["tanggal", "jam", "no_nota", "jenis", "pelanggan_nama", "pelanggan_hp", "pelanggan_alamat", "total",
               "hpp", "bayar", "diterima", "kembali", "kasir"]].sort_values(["tanggal", "jam"]).rename(columns={
        "tanggal": "Tanggal", "jam": "Jam", "no_nota": "No nota", "jenis": "Jenis", "pelanggan_nama": "Pelanggan",
        "pelanggan_hp": "No HP", "pelanggan_alamat": "Alamat", "total": "Total", "hpp": "HPP", "bayar": "Bayar",
        "diterima": "Diterima", "kembali": "Kembali", "kasir": "Kasir"})
    nota["Jenis"] = nota["Jenis"].map({"delivery": "Diantar", "pickup": "Ambil sendiri"})
    nota["Laba kotor"] = nota["Total"] - nota["HPP"]
    nomap = dict(zip(pj["id"], pj["no_nota"]))
    barang = it.assign(no_nota=it["penjualan_id"].map(nomap))[["tanggal", "no_nota", "nama", "qty", "harga", "subtotal", "modal_efektif", "hpp", "laba"]].rename(columns={
        "tanggal": "Tanggal", "no_nota": "No nota", "nama": "Barang", "qty": "Jumlah", "harga": "Harga jual",
        "subtotal": "Subtotal", "modal_efektif": "Modal per barang", "hpp": "HPP", "laba": "Laba kotor"}).sort_values("Tanggal")
    kul = D["kulakan_item"].merge(D["kulakan"][["id", "pemasok"]], left_on="kulakan_id", right_on="id", how="left")
    kul = kul.reindex(columns=["tanggal", "pemasok", "nama", "qty", "harga", "subtotal"]).rename(columns={
        "tanggal": "Tanggal", "pemasok": "Pemasok", "nama": "Barang", "qty": "Jumlah", "harga": "Harga beli", "subtotal": "Subtotal"})
    by = D["biaya"].reindex(columns=["tanggal", "kategori", "keterangan", "jumlah"]).rename(columns={
        "tanggal": "Tanggal", "kategori": "Jenis", "keterangan": "Keterangan", "jumlah": "Jumlah"})
    H = L.harian(D, d1, d2).reset_index()
    R = L.ringkas(D)
    ring = pd.DataFrame([("Pemasukan (penjualan)", R["pemasukan"]), ("Modal barang terjual (HPP)", R["hpp"]),
                         ("Laba kotor", R["laba_kotor"]), ("Biaya operasional", R["biaya"]), ("Laba bersih", R["laba_bersih"]),
                         ("Belanja kulakan", R["kulakan"]), ("Arus kas", R["arus_kas"]), ("Jumlah nota", R["nota"]),
                         ("Cash", R["cash"]), ("QRIS", R["qris"])], columns=["Keterangan", "Nilai"])
    pel = pd.DataFrame(data.pelanggan()).reindex(columns=["nama", "hp", "alamat", "dibuat"]).rename(columns={
        "nama": "Nama", "hp": "No HP", "alamat": "Alamat", "dibuat": "Didaftarkan"})
    stok = L.stok().drop(columns=["id"])
    files = [("Ringkasan bulan", ring), ("Akumulasi harian", H), ("Daftar nota", nota), ("Penjualan per barang", barang),
             ("Kulakan", kul), ("Biaya operasional", by), ("Pelanggan", pel), ("Stok", stok)]
    tag = d1[:7]
    st.markdown(f"### {L.nama_bulan(y, m)}")
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        for name, df in files:
            df.to_excel(xw, sheet_name=name[:31], index=False)
    st.download_button("⬇️ Unduh SEMUA dalam 1 file Excel", buf.getvalue(), f"pembukuan-{tag}.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")
    st.caption("Atau unduh satu per satu sebagai CSV:")
    cols = st.columns(2)
    for i, (name, df) in enumerate(files):
        cols[i % 2].download_button(f"{name} ({len(df)} baris)", csv_bytes(df),
                                    f"{name.lower().replace(' ', '-')}-{tag}.csv", "text/csv", width="stretch", key="dl" + name)


# =========================================================================== PENGATURAN
def hal_pengaturan():
    ui.brand("Pengaturan")
    s = data.pengaturan()
    with st.form("toko"):
        st.markdown("#### Data toko (tampil di nota)")
        a, b = st.columns(2)
        nama = a.text_input("Nama toko", s.get("nama_toko") or "Toko Bang Jecko")
        hp = b.text_input("No HP / WA toko", s.get("hp_toko") or "")
        alamat = st.text_input("Alamat toko", s.get("alamat_toko") or "")
        cat = st.text_input("Tulisan di bawah nota", s.get("catatan_nota") or "Terima kasih sudah berbelanja!")
        kertas = st.radio("Lebar kertas printer", ["58", "80"], index=1 if s.get("kertas") == "80" else 0,
                          format_func=lambda v: f"{v} mm", horizontal=True)
        if st.form_submit_button("Simpan data toko", type="primary"):
            data.set_pengaturan(nama_toko=nama, hp_toko=hp, alamat_toko=alamat, catatan_nota=cat, kertas=kertas)
            st.toast("Tersimpan")
            st.rerun()
    a, b = st.columns(2)
    with a, st.form("pin", clear_on_submit=True):
        st.markdown("#### PIN kasir (Web 1)")
        if ui.kunci_masih_bawaan("kasir"):
            st.warning("PIN kasir masih bawaan: 1234")
        p1 = st.text_input("PIN baru (4–6 angka)", type="password")
        if st.form_submit_button("Ganti PIN kasir"):
            if p1.isdigit() and 4 <= len(p1) <= 6:
                ui.ganti_kunci("kasir", p1)
                st.success("PIN kasir diganti. Beritahu karyawan.")
            else:
                st.error("PIN harus 4–6 angka.")
    with b, st.form("pw", clear_on_submit=True):
        st.markdown("#### Password owner (Web 2)")
        old = st.text_input("Password lama", type="password")
        new = st.text_input("Password baru (min. 6 karakter)", type="password")
        if st.form_submit_button("Ganti password owner"):
            if not ui.cek_kunci("owner", old):
                st.error("Password lama salah.")
            elif len(new) < 6:
                st.error("Minimal 6 karakter.")
            else:
                ui.ganti_kunci("owner", new)
                st.success("Password owner diganti.")
    st.divider()
    st.caption(f"Database: {'Supabase (online)' if data.store().mode == 'supabase' else 'DEMO lokal (sementara)'}")
    if st.button("Keluar"):
        ss.owner = False
        st.rerun()


# =========================================================================== MAIN
if not ss.owner:
    login()
    st.stop()

pg = st.navigation(position="top", pages=[
    st.Page(hal_ringkasan, title="Ringkasan", icon="📊", default=True, url_path="ringkasan"),
    st.Page(hal_harian, title="Harian", icon="📒", url_path="harian"),
    st.Page(hal_kulakan, title="Kulakan", icon="🛒", url_path="kulakan"),
    st.Page(hal_biaya, title="Biaya", icon="💸", url_path="biaya"),
    st.Page(hal_stok, title="Stok", icon="📦", url_path="stok"),
    st.Page(hal_produk, title="Produk & harga", icon="🏷️", url_path="produk"),
    st.Page(hal_pelanggan, title="Pelanggan", icon="👥", url_path="pelanggan"),
    st.Page(hal_unduh, title="Unduh", icon="⬇️", url_path="unduh"),
    st.Page(hal_pengaturan, title="Pengaturan", icon="⚙️", url_path="pengaturan"),
])
pg.run()
if st.button("🔄 Muat ulang data terbaru", key="reload"):
    data.refresh()
    st.rerun()
