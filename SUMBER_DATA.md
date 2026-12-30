# Sumber dan cakupan data pengiriman berpendingin

[Refrigerated Truck Volumes](https://agtransport.usda.gov/Truck/Refrigerated-Truck-Volumes/rfpn-7etz) berasal dari **USDA Agricultural Marketing Service, Market News, Specialty Crops**. Divisi Transportation Services menerbitkannya di Open Ag Transport Data. Lihat [kamus data dan metodologi resmi](https://agtransport.usda.gov/api/views/rfpn-7etz.json) dan [dasbor transportasi berpendingin USDA](https://agtransport.usda.gov/stories/s/56s5-rpde).

## Cakupan salinan

Berkas `volume_usda.csv.gz` memuat **449.510 baris dan 14 kolom** untuk 154 distrik asal dan 239 komoditas buah serta sayur. Tanggal laporan harian membentang dari 27 Desember 2023 sampai 15 Desember 2026. USDA memperbarui versi ini pada 17 Desember 2026. Pengunduhan dilakukan pada 27 Desember 2026.

Kriteria pemilihan memakai tanggal penutupan pekan USDA, yaitu `tuesday_week_ending` mulai 1 Januari 2024 hingga sebelum 1 Januari 2027. Terdapat 155 pekan yang berakhir pada hari Selasa, dari 2 Januari 2024 sampai 15 Desember 2026. Itulah sebabnya beberapa tanggal harian pada akhir Desember 2023 ikut tercakup. Tahun 2026 belum lengkap.

| Tahun akhir pekan pelaporan | Jumlah pekan | Baris harian | Unduh ulang dari USDA |
|---|---:|---:|---|
| 2024 | 53 | 154.505 | [CSV 2024](https://agtransport.usda.gov/resource/rfpn-7etz.csv?%24where=tuesday_week_ending+%3E%3D+%272024-01-01T00%3A00%3A00%27+AND+tuesday_week_ending+%3C+%272025-01-01T00%3A00%3A00%27&%24order=date%2Corigin%2Cdistrict%2Ccommodity%2Cmode%2Cregion%2Ctenkunits&%24limit=200000) |
| 2025 | 52 | 152.480 | [CSV 2025](https://agtransport.usda.gov/resource/rfpn-7etz.csv?%24where=tuesday_week_ending+%3E%3D+%272025-01-01T00%3A00%3A00%27+AND+tuesday_week_ending+%3C+%272026-01-01T00%3A00%3A00%27&%24order=date%2Corigin%2Cdistrict%2Ccommodity%2Cmode%2Cregion%2Ctenkunits&%24limit=200000) |
| 2026 | 50 | 142.525 | [CSV 2026](https://agtransport.usda.gov/resource/rfpn-7etz.csv?%24where=tuesday_week_ending+%3E%3D+%272026-01-01T00%3A00%3A00%27+AND+tuesday_week_ending+%3C+%272027-01-01T00%3A00%3A00%27&%24order=date%2Corigin%2Cdistrict%2Ccommodity%2Cmode%2Cregion%2Ctenkunits&%24limit=200000) |

Ketiga unduhan memiliki batas 200.000 baris per tahun. Seluruh hasil berada di bawah batas tersebut. Data disatukan menurut urutan tahun dengan satu kepala kolom dan dikompresi menggunakan gzip. Semua kolom, nilai kosong, nilai nol dan nilai negatif dari sumber tetap disertakan. Hasil baca ulang sesuai dengan tiga unduhan yang digabungkan. [Kueri agregat terpisah ke USDA](https://agtransport.usda.gov/resource/rfpn-7etz.csv?%24select=count%28%2A%29%2C+min%28date%29%2C+max%28date%29%2C+count%28distinct+district%29%2C+count%28distinct+commodity%29%2C+count%28distinct+tuesday_week_ending%29&%24where=tuesday_week_ending+%3E%3D+%272024-01-01T00%3A00%3A00%27+AND+tuesday_week_ending+%3C+%272027-01-01T00%3A00%3A00%27+) mengonfirmasi jumlah baris, tanggal minimum dan maksimum, serta jumlah distrik, komoditas dan pekan pada saat pengunduhan. USDA merevisi data secara berkala sehingga pengunduhan berikutnya dapat menghasilkan angka berbeda.

SHA-256 berkas terkompresi `73318783f7a22af2ecc69a0c16d47fe57a58d0a0a814f5831e6a8e4df9d024c5`

## Variabel dan interpretasi

| Variabel | Makna |
|---|---|
| `date` | Tanggal laporan pergerakan komoditas. |
| `weekday`, `month`, `year`, `quarter` | Hari dalam pekan, bulan, tahun, dan triwulan dari tanggal laporan. |
| `tuesday_week_ending`, `week` | Tanggal akhir pekan pelaporan menurut USDA dan nomor pekannya. |
| `season` | Musim pemasaran komoditas. Nilainya dapat berbeda dari tahun kalender. |
| `mode` | Moda angkutan. Seluruh baris dalam salinan ini berlabel TRUCK. |
| `region`, `origin`, `district` | Wilayah versi Transportation Services, kelompok asal versi Market News, dan distrik asal. Sebagian distrik terhubung dengan lebih dari satu wilayah. |
| `commodity` | Jenis buah atau sayur yang dilaporkan. |
| `tenkunits` | Volume pengiriman. Satu unit setara dengan 10.000 pon atau sekitar 4,536 ton metrik. |

Satu baris menyatakan laporan volume berdasarkan komoditas dan lokasi pada suatu tanggal. Setelah menyisihkan 162 nilai volume kosong, 101 nol, dan 13 negatif, tersisa 449.234 baris positif. Tidak ada duplikat persis. Dengan menggabungkan distrik dan pekan, terdapat 12.199 kelompok dengan volume positif. Sebanyak 7.792 kelompok mencakup minimal dua komoditas.

Kehadiran dua komoditas pada distrik dan pekan yang sama dapat membantu merencanakan kapasitas penanganan barang. Data tidak memuat nomor pesanan, kendaraan, saldo persediaan atau syarat suhu penyimpanan. Kemunculan bersama tidak membuktikan kedua jenis barang berada dalam satu truk atau aman disimpan bersama. USDA menyebut cakupan laporan tidak menyeluruh dan volume terbaru dapat bertambah setelah revisi.
