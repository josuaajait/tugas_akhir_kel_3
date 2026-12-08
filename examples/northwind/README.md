# Spec acuan dari Northwind (Microsoft sql-server-samples)

Sumber skema: `samples/databases/northwind-pubs/instnwnd.sql` di
https://github.com/microsoft/sql-server-samples/tree/master/samples/databases/northwind-pubs
(dibaca 8 Desember 2026). Folder itu juga berisi `instpubs.sql` (database *pubs*), tetapi yang dipakai di sini hanya Northwind.

Diambil 4 tabel inti alur jual-beli: **categories → products**, dan **customers → orders**.
`Order Details` tidak diambil karena primary key-nya komposit `(OrderID, ProductID)`, yang belum didukung oleh spec.

Semua file lolos `critic_agent.typed_spec.load_spec`, dan kontrak serta scaffold harness-nya berhasil dibangun
(`typed_resources.resource_contract`/`render_resource`). Spec ini **belum pernah dijalankan** di Docker.

| File | Tabel asal | Field | Fitur spec yang dipakai |
|---|---|---|---|
| `categories.json` | Categories | 2 | string wajib, text nullable |
| `customers.json` | Customers | 11 | primary key string manual (`customer_code`, tepat 5 karakter, unique) |
| `products.json` | Products | 9 | decimal 4 desimal + integer nullable dengan default 0, boolean `sometimes` default false |
| `orders.json` | Orders | 13 | date (`Y-m-d`), decimal 4 desimal default 0, banyak string nullable |

## Pemetaan tipe

| SQL Server | Spec |
|---|---|
| `nvarchar(n)` / `nchar(n)` | `string` + `max:n` (nchar(5) → `min:5`, `max:5`) |
| `ntext` | `text` |
| `int` (FK) | `integer` + `min:1` |
| `smallint` | `integer` + `max:32767` |
| `money` | `decimal` + `decimal:0,4` (4 angka di belakang koma, sama dengan aslinya; kolom `decimal(15, 4)`) |
| `bit` | `boolean` |
| `datetime` | `date` (`Y-m-d`, komponen jam dibuang) |
| `NOT NULL` / `NULL` | `required` / `nullable` |
| `NOT NULL DEFAULT x` | `sometimes` + `default: x` (boleh tidak dikirim, tidak boleh `null`) |
| `NULL DEFAULT (0)` | `nullable` + `default: 0` |
| `CHECK (x >= 0)` | `min:0` |

## Penyimpangan dari skema asli (penting untuk naskah)

1. **Relasi/foreign key tidak ditegakkan.** `products.supplier_id`, `products.category_id`, `orders.employee_id`,
   `orders.ship_via` dan `orders.customer_code` hanya divalidasi tipe/batas; aturan `exists:` belum didukung spec.
   Tabel `suppliers`, `employees`, `shippers` tidak dibuat.
2. **Nama kolom diubah ke snake_case** (`CategoryName` → `category_name`), dan `CustomerID` → `customer_code`
   (di tabel customers dan orders) agar tidak terbaca sebagai FK auto increment. `customer_code` hanya dibatasi
   panjang tepat 5 karakter, sesuai `nchar(5)`.
3. **`CategoryID`, `ProductID`, `OrderID`** (IDENTITY) diganti `id` auto increment bawaan Laravel.
4. **Kolom gambar dibuang:** `Categories.Picture` (image).
5. **`orders.customer_code` dibuat wajib.** Di skema asli semua kolom Orders boleh NULL, tetapi harness
   mensyaratkan minimal satu kolom wajib.
6. `datetime` dipotong ke tanggal saja (belum ada tipe `datetime`).
7. `money` presisi totalnya 15 digit (aslinya 19); nilai di spec dibatasi ±1.000.000.
