# Toko Bang Jecko — Kasir & Pembukuan

Dua aplikasi web (Streamlit) yang memakai **satu database yang sama** (Supabase):

| | File | Untuk siapa | Isi |
|---|---|---|---|
| **Web 1 — Kasir** | `kasir_app.py` | Karyawan (PIN) | Ambil sendiri / Diantar → pilih pelanggan → pilih barang (bergambar) & harga sesuai rentang → cek pesanan → Cash / QRIS → nota (cetak / gambar PNG) |
| **Web 2 — Owner** | `owner_app.py` | Pemilik (password) | Ringkasan & grafik bulanan, pembukuan harian, kulakan, biaya operasional, stok, produk & harga, pelanggan, unduh CSV/Excel, pengaturan |

Setiap transaksi dari Web 1 langsung masuk ke Web 2. Pengguna **tidak perlu akun apa pun**, cukup buka link lalu masukkan PIN/password.

---

## Cara memasang (sekali saja, ±20 menit)

### 1. Buat database di Supabase (gratis)
1. Buka **supabase.com** → *Start your project* → masuk pakai akun GitHub.
2. *New project* → nama `toko-bang-jecko`, buat password database, pilih region **Southeast Asia (Singapore)** → *Create*.
3. Setelah jadi, buka menu **SQL Editor** → *New query* → salin **seluruh isi file `schema.sql`** → tempel → **Run**.
   Muncul "Success" = tabel dan 24 barang awal sudah dibuat.
4. Buka **Project Settings → API** (atau *API Keys*), catat:
   - **Project URL** → contoh `https://abcdxyz.supabase.co`
   - **service_role key** (atau *secret key* `sb_secret_...`) → klik *Reveal*, salin.
   > Key ini rahasia. Jangan ditaruh di GitHub, hanya di *Secrets* Streamlit.

### 2. Pasang di Streamlit Community Cloud
1. Buka **share.streamlit.io** → masuk pakai GitHub.
2. *Create app* → *Deploy a public app from GitHub*:
   - Repository: `daffantara-jeko/toko-bang-jecko`
   - Branch: `main`
   - Main file path: **`kasir_app.py`**
   - App URL: misalnya `kasir-bangjecko`
3. Klik **Advanced settings → Secrets**, tempel (ganti dengan punyamu):
   ```toml
   SUPABASE_URL = "https://abcdxyz.supabase.co"
   SUPABASE_KEY = "service_role-key-kamu"
   KASIR_PIN = "1234"
   OWNER_PASSWORD = "password-owner-kamu"
   ```
4. **Deploy**. Ini Web 1 (Kasir).
5. Ulangi langkah 2–4 untuk **Web 2**: repo yang sama, Main file path **`owner_app.py`**, App URL misalnya `owner-bangjecko`, Secrets **sama persis**.

Selesai: dua link, misalnya
- Kasir: `https://kasir-bangjecko.streamlit.app`
- Owner: `https://owner-bangjecko.streamlit.app` (jangan dibagikan ke karyawan)

### 3. Setelah aktif
- Masuk Web 2 → **Pengaturan**: isi nama/alamat/no WA toko (tampil di nota), pilih lebar kertas printer, ganti PIN kasir & password owner.
- Web 2 → **Kulakan**: catat belanja stok pertama, supaya harga modal terisi dan laba terhitung benar.
- Web 2 → **Produk & harga**: isi *Stok awal*, ganti foto barang kalau mau.
- Di HP karyawan: buka link kasir → menu browser → **Tambahkan ke layar utama**, supaya seperti aplikasi.

---

## Cara menghitung
- **Pemasukan** = total semua nota penjualan.
- **HPP (modal terjual)** = jumlah barang terjual × harga modal barang itu saat terjual (diambil dari kulakan terakhir).
- **Laba kotor** = Pemasukan − HPP.
- **Biaya operasional** = listrik, bensin, gaji, sewa, dll (menu *Biaya operasional*).
- **Laba bersih** = Laba kotor − Biaya operasional.
- **Pengeluaran** = Belanja kulakan + Biaya operasional.
- **Arus kas** = Pemasukan − Kulakan − Biaya (uang yang benar-benar tersisa).
- **Sisa stok** = Stok awal + Masuk (kulakan) − Keluar (terjual).

## Mencetak nota
- Tombol **🖨️ CETAK NOTA** membuka jendela cetak browser (printer USB/WiFi, atau printer Bluetooth yang terpasang di HP).
- **Simpan gambar nota (PNG)** → cetak lewat aplikasi printer thermal Bluetooth (mis. *RawBT* di Android), atau kirim ke WhatsApp pelanggan.
- Lebar 58 mm / 80 mm diatur di Web 2 → Pengaturan.

## Catatan
- Kalau Secrets belum diisi, aplikasi berjalan dalam **mode DEMO** (data sementara, hilang saat restart).
- Aplikasi Streamlit gratis akan "tidur" kalau tidak dibuka ±12 jam. Cukup tekan tombol *Yes, get this app back up* dan tunggu ±30 detik.
- Proyek Supabase gratis dijeda kalau tidak dipakai 7 hari berturut-turut; toko yang buka setiap hari aman.
- Unduh Excel tiap bulan (Web 2 → *Unduh CSV / Excel*) sebagai cadangan.

## Menjalankan di komputer sendiri
```bash
pip install -r requirements.txt
streamlit run kasir_app.py      # Web 1
streamlit run owner_app.py      # Web 2
```
