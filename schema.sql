-- =====================================================================
-- Database Toko Bang Jecko (Supabase / PostgreSQL)
-- Cara pakai: Supabase > SQL Editor > New query > tempel semua ini > Run
-- =====================================================================

create table if not exists produk (
  id text primary key,
  nama text not null,
  kategori text default 'Lainnya',
  ikon text default 'kotak',
  harga_min integer default 0,
  harga_max integer default 0,
  harga_modal integer default 0,
  stok_awal integer default 0,
  foto text,
  aktif boolean default true,
  urut integer default 0
);

create table if not exists pelanggan (
  id text primary key,
  nama text not null,
  hp text,
  alamat text,
  dibuat text
);

create table if not exists penjualan (
  id text primary key,
  no_nota text,
  waktu text,
  tanggal date not null,
  jam text,
  jenis text,
  pelanggan_id text,
  pelanggan_nama text,
  pelanggan_hp text,
  pelanggan_alamat text,
  total integer default 0,
  hpp integer default 0,
  bayar text,
  diterima integer default 0,
  kembali integer default 0,
  kasir text
);
create index if not exists penjualan_tanggal on penjualan (tanggal);

create table if not exists penjualan_item (
  id text primary key,
  penjualan_id text references penjualan(id) on delete cascade,
  tanggal date not null,
  produk_id text,
  nama text,
  qty integer default 0,
  harga integer default 0,
  modal integer default 0,
  subtotal integer default 0
);
create index if not exists penjualan_item_tanggal on penjualan_item (tanggal);

create table if not exists kulakan (
  id text primary key,
  waktu text,
  tanggal date not null,
  pemasok text,
  catatan text,
  total integer default 0
);

create table if not exists kulakan_item (
  id text primary key,
  kulakan_id text references kulakan(id) on delete cascade,
  tanggal date not null,
  produk_id text,
  nama text,
  qty integer default 0,
  harga integer default 0,
  subtotal integer default 0
);

create table if not exists biaya (
  id text primary key,
  tanggal date not null,
  kategori text,
  keterangan text,
  jumlah integer default 0,
  waktu text
);

create table if not exists pengaturan (
  kunci text primary key,
  nilai text
);

-- Kunci semua tabel: hanya aplikasi (pakai service_role key) yang boleh baca/tulis.
alter table produk enable row level security;
alter table pelanggan enable row level security;
alter table penjualan enable row level security;
alter table penjualan_item enable row level security;
alter table kulakan enable row level security;
alter table kulakan_item enable row level security;
alter table biaya enable row level security;
alter table pengaturan enable row level security;

-- Daftar barang awal
insert into produk (id, nama, kategori, ikon, harga_min, harga_max, urut) values
  ('le-galon', 'Le Minerale galon', 'Le Minerale', 'galon', 23000, 26000, 1),
  ('le-600', 'Le Minerale 600ml', 'Le Minerale', 'botol', 47000, 50000, 2),
  ('le-1500', 'Le Minerale 1500ml', 'Le Minerale', 'botol_besar', 55000, 56000, 3),
  ('le-330', 'Le Minerale 330ml', 'Le Minerale', 'botol_kecil', 38000, 39000, 4),
  ('aqua-galon-isi', 'Galon Aqua + isi', 'Aqua', 'galon', 75000, 75000, 5),
  ('aqua-isi-ulang', 'Aqua galon isi ulang', 'Aqua', 'galon', 20500, 22000, 6),
  ('aqua-600', 'Aqua 600ml', 'Aqua', 'botol', 47000, 47000, 7),
  ('aqua-1500', 'Aqua 1500ml', 'Aqua', 'botol_besar', 55000, 56000, 8),
  ('aqua-330', 'Aqua 330ml', 'Aqua', 'botol_kecil', 38000, 39000, 9),
  ('aqua-gelas', 'Aqua gelas', 'Aqua', 'gelas', 38000, 39000, 10),
  ('vit-galon', 'VIT galon', 'VIT', 'galon', 19000, 19000, 11),
  ('vit-550', 'VIT 550ml', 'VIT', 'botol', 34000, 35000, 12),
  ('vit-1500', 'VIT 1500ml', 'VIT', 'botol_besar', 35000, 35000, 13),
  ('vit-330', 'VIT 330ml', 'VIT', 'botol_kecil', 33000, 33000, 14),
  ('vit-gelas', 'VIT gelas', 'VIT', 'gelas', 22500, 24000, 15),
  ('vit-220', 'VIT 220ml Moksa', 'VIT', 'gelas', 20000, 20000, 16),
  ('cleo-isi-ulang', 'Cleo galon isi ulang', 'Cleo', 'galon', 20000, 22000, 17),
  ('cleo-mini', 'Cleo mini', 'Cleo', 'botol_kecil', 19000, 20000, 18),
  ('nestle-galon', 'Nestle galon', 'Nestle', 'galon', 23000, 25000, 19),
  ('gas-melon', 'Gas melon (isi)', 'Gas', 'gas_melon', 19000, 20000, 20),
  ('gas-55', 'Gas 5,5 kg', 'Gas', 'gas_besar', 120000, 120000, 21),
  ('gas-12', 'Gas 12 kg', 'Gas', 'gas_besar', 245000, 245000, 22),
  ('gas-melon-tabung', 'Gas melon + tabung', 'Gas', 'gas_melon', 190000, 190000, 23),
  ('teh-pucuk', 'Teh Pucuk', 'Lainnya', 'teh', 63000, 65000, 24)
on conflict (id) do nothing;

insert into pengaturan (kunci, nilai) values
  ('nama_toko', 'Toko Bang Jecko'),
  ('catatan_nota', 'Terima kasih sudah berbelanja!'),
  ('kertas', '58')
on conflict (kunci) do nothing;
