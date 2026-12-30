# Proyek 02 · Pola pengiriman sayuran

Kapan petugas perlu mengecek jadwal brokoli jika daftar kiriman memuat kembang kol? Data [USDA AMS](https://agtransport.usda.gov/Truck/Refrigerated-Truck-Volumes/rfpn-7etz) menunjukkan perbedaan besar antara pekan Padat dan Ringan. Proyek ini memakai K-Means untuk mengenali tingkat aktivitas, kemudian Apriori untuk mencari pasangan produk di setiap kelompok.

## Mulai di Windows

1. Buka folder hasil kloning repositori atau ekstrak seluruh ZIP. Biarkan folder `Dataset`, `aset` dan `.streamlit` di tempatnya.
2. Klik dua kali **Mulai_Streamlit.bat**. Biarkan jendela perintah terbuka selama demo. Jika peramban tidak terbuka, gunakan alamat lokal yang muncul di jendela tersebut.
3. Coba **Contoh padat**, lalu **Contoh ringan**. Klik **Lihat semua pasangan** untuk memeriksa angka sebelum membuat keputusan.
4. Untuk menghentikan aplikasi yang dijalankan dari peluncur, tekan **Ctrl+C** di jendela perintah.

Jika Python atau paket belum tersedia, ikuti bagian Instalasi. Aplikasi membaca salinan data lokal tanpa login. Saat pertama dibuka, aplikasi menyiapkan data dan melatih model. Pengaturan simulasi dan filter selanjutnya memakai hasil yang tersimpan selama sesi berjalan. Lihat [pratinjau aplikasi](Pratinjau_Streamlit.png) untuk contoh tampilannya.

## Bahan presentasi

- [**02_Pengiriman_Sayuran_Mudah_Dipahami.pptx**](02_Pengiriman_Sayuran_Mudah_Dipahami.pptx) memuat sampul, 12 slide isi dan penutup. Slide 7–9 membandingkan empat cara pengelompokan, menjelaskan tiga syarat aturan dan menunjukkan hasil validasi per triwulan 2025. Slide 10–11 membandingkan daftar awal dengan prioritas pada 2026 dan menjelaskan mengapa pekan ringan tetap perlu diperiksa manual. Slide 12–13 menampilkan contoh Streamlit dan rencana uji coba selama empat pekan.
  Buka **Slide Show** di PowerPoint desktop untuk memakai Morph, menu bagian dan tombol putar 3D. Pilih **Tindakan** untuk menuju contoh aplikasi. Saat demo langsung, buka tab **Simulasi** di Streamlit dan pilih **Contoh padat**. Catatan pembicara memuat penjelasan angka dan rujukan. Aplikasi presentasi lain mungkin hanya menampilkan gambar diam.
- **02_Pola_Pengiriman_Sayuran.ipynb** berisi tujuh bagian dan 25 langkah kode, masing-masing dengan tujuan, penjelasan kode dan catatan hasil. Di Jupyter, buka notebook dari folder proyek lalu pilih *Restart Kernel and Run All Cells*. Di Colab, unggah notebook dan pilih `Dataset/volume_usda.csv.gz` ketika diminta. CSV tidak perlu diekstrak.
- **SUMBER_DATA.md** menjelaskan cakupan, kolom, satuan dan cara memperoleh data. Sampel 449.510 laporan dari 154 distrik memuat 239 komoditas buah dan sayur. Sebanyak 449.234 laporan positif membentuk 12.199 pengamatan mingguan dari 152 distrik. Pekan terakhir berakhir pada Selasa, 15 Desember 2026.
- **streamlit_app.py** mengatur antarmuka. **engine.py** memuat pemrosesan data, K-Means, aturan pasangan dan uji waktu. **prioritas.py** menilai konsistensi aturan, **banding_klaster.py** membandingkan pemisahan kelompok, dan **evaluasi.py** menghasilkan tabel yang ditampilkan di aplikasi. **test_proyek.py** memeriksa model, aplikasi dan pemisahan periode.

## Alur demo singkat

| Tab | Apa yang dapat dicoba |
|---|---|
| Simulasi | Masukkan tonase total semua komoditas dalam satu distrik, hari aktif, dan produk utama. Buka bagian posisi rencana untuk melihatnya pada grafik. |
| Pasangan | Aktifkan **Hanya pasangan prioritas** untuk melihat pola yang berulang. Ubah segmen atau batas pencarian, lalu unduh hasil latih dan uji. Pilih Global untuk melihat semua tingkat aktivitas sekaligus. |
| Riwayat | Bandingkan volume mingguan dan frekuensi kemunculan produk menurut tahun, distrik dan segmen. Unduh rincian sesuai filter. |
| Uji model | Bandingkan **Prioritas**, **Semua aturan** dan **Wilson**. Lihat jumlah yang bertahan per triwulan, pemilihan 2–5 klaster dan perbandingan algoritma. |

**Contoh padat.** Ketika kembang kol tercatat di distrik yang sedang sibuk, brokoli juga muncul pada 534 dari 569 pengamatan uji, atau **93,85%**. Pada kelompok Ringan angkanya hanya 6 dari 48, atau **12,50%**. Gunakan temuan ini untuk menentukan apa yang perlu dicek di daftar kiriman. Dua komoditas dalam satu distrik dan pekan belum tentu diangkut bersama.

**Contoh ringan.** Di antara 41 pengamatan Ringan yang mencatat tomat ceri, 31 juga mencatat mentimun. Namun pasangan itu hanya muncul pada 31 dari 1.810 pengamatan Ringan, atau **1,71%**. Angka ini di bawah batas 2%, sehingga pengecekan otomatis perlu ditunda.

**Satuan.** Satu unit USDA setara 10.000 pon atau 4,5359237 ton metrik. Dua contoh pada aplikasi memakai tonase yang setara dengan 1.100 dan 85 unit pada notebook, dibulatkan menjadi empat desimal ton.

**Cakupan simulasi.** Notebook memperagakan dua rencana mingguan dan menolak volume di luar rentang latih. Aplikasi memperluas pencarian ke semua produk, memberi tahu bila belum tersedia aturan, dan menandai volume di luar rentang data. Untuk volume di luar rentang, konfirmasikan langsung dengan pengirim.

## Membaca evaluasi

Tiap pengamatan mencakup satu distrik asal selama satu pekan. Model mempelajari volume aktual dan hari aktif dari 8.277 pengamatan tahun 2024–2025. Pengujian memakai 3.922 pengamatan pada 2026. Pengolahan dan pemilihan aturan menggunakan data sebelum 2026. Parameter yang diuji untuk penyaringan berasal dari aturan awal atau ditetapkan sebelum membandingkan kandidat. Tahun 2026 belum lengkap dan pernah dianalisis pada versi awal. Sebanyak 114 dari 121 distrik uji sudah muncul saat pelatihan.

| Ukuran | Latih | Uji 2026 | Cara membaca |
|---|---:|---:|---|
| Silhouette | 0,5124 | 0,4960 | Lebih tinggi berarti kelompok lebih terpisah. Sampel acak 2.000, seed 42. |
| Davies–Bouldin | 0,7845 | 0,7993 | Lebih rendah berarti kelompok lebih kompak dan terpisah. Seluruh pengamatan dipakai. |

Pemisahan kedua segmen cukup konsisten, meski sebagian pengamatan dekat batas. K-Means dengan dua klaster unggul menurut Silhouette latih dan pada tiga dari empat triwulan validasi. DBI latih terendah diperoleh empat klaster. Lima inisialisasi acak menghasilkan kesamaan kelompok yang tinggi dengan Adjusted Rand Index minimum 0,9990.

Aturan A → B lolos bila sedikitnya 2% pengamatan dalam kelompok memuat keduanya (*support*), B hadir pada sedikitnya 70% pengamatan dengan A (*confidence*), dan B setidaknya 1,20 kali lebih sering hadir ketika ada A dibanding frekuensi biasanya (*lift*). Di dalam setiap tingkat prioritas, peringkat memakai selisih frekuensi bersama dengan frekuensi yang diharapkan jika A dan B independen (*leverage*). Semua ukuran dihitung ulang pada periode berikutnya menggunakan daftar aturan yang sama.

### Pembanding awal

| Kelompok | Aturan yang bertahan pada 2026 | Rata-rata yang bertahan per triwulan 2025 |
|---|---:|---:|
| Padat | 2.477 / 2.902 (85,35%) | 80,09% |
| Ringan | 10 / 15 (66,67%) | 34,45% |
| Global | 1.575 / 1.791 (87,94%) | 78,99% |

### Optimasi untuk aturan yang berulang

Empat kali pengujian dilakukan pada triwulan berikutnya sepanjang 2025. Setiap putaran dimulai dengan seluruh data dari awal 2024 hingga akhir triwulan sebelumnya. Skala, klaster, kamus produk dan aturan selalu dibentuk ulang hanya dari riwayat yang tersedia. Pada setiap putaran, aturan **prioritas** wajib lolos ketiga ambang pada data latih gabungan serta sedikitnya **tiga dari empat triwulan latih terakhir**. Aturan lain tetap dapat dilihat dalam aplikasi.

Perbandingan fitur menunjukkan alasan mempertahankan volume mingguan. Menggunakan rata-rata volume per hari aktif menaikkan Silhouette validasi dari 0,4963 menjadi 0,5046 pada ruang ukur yang sama, tetapi menurunkan ketahanan aturan awal Ringan dari 34,45% menjadi 19,69%. Rata-rata Silhouette Ward mencapai 0,4873 dan Gaussian Mixture 0,4161. Untuk Ward, data baru dipetakan ke pusat klaster latih terdekat. Lihat [perbandingan klaster](hasil/klaster_2025.csv).

| Rata-rata ketahanan aturan tiap triwulan 2025 | Awal | Wilson | Prioritas |
|---|---:|---:|---:|
| Padat | 80,09% | 84,17% | **85,71%** |
| Ringan | 34,45% | 44,19% | **44,27%** |
| Global | 78,99% | **86,00%** | 84,04% |

Wilson menggunakan batas bawah satu sisi 95% untuk support dan confidence, dengan syarat lift awal tetap berlaku. Ini penyangga terhadap sampel kecil. Pengamatan dari distrik yang berulang bisa berkorelasi. Aturan prioritas lebih sering bertahan daripada aturan awal pada keempat triwulan untuk kedua segmen. Di segmen Ringan, rata-rata cakupan prioritas 51,00% dari semua aturan, sedangkan Wilson hanya 29,19%. Lihat [hasil validasi lengkap](hasil/validasi_2025.csv).

### Pengujian ulang 2026

Daftar prioritas untuk evaluasi 2026 memakai empat triwulan 2025 sebagai pemeriksaan konsistensi. Daftar ini dibekukan sebelum menghitung metrik uji. Mengubah seluruh indikator kehadiran produk uji menjadi kosong dalam tes otomatis tidak mengubah pemilihan, peringkat atau hasil latih.

| Kelompok | Aturan awal | Prioritas | Lolos uji dari prioritas | Proporsi | Aturan awal yang lolos uji tetapi tersisih |
|---|---:|---:|---:|---:|---:|
| Padat | 2.902 | 2.451 | 2.275 | 92,82% | 202 |
| Ringan | 15 | 5 | 5 | 100% | 5 |
| Global | 1.791 | 1.492 | 1.411 | 94,57% | 164 |

**Daftar lebih pendek menukar cakupan dengan konsistensi.** Pada pekan Padat jumlah aturan yang gagal uji turun dari 425 menjadi 176. Sebanyak 202 aturan yang sebenarnya bertahan juga tersisih. Pada pekan Ringan, hanya 2, 1, 4 dan 3 dari lima aturan pilihan yang bertahan di masing-masing triwulan 2026. Hasil 5/5 pada data gabungan harus dibaca bersama variasi ini. Triwulan terakhir belum lengkap. Lihat [pengujian per periode](hasil/uji_2026.csv).

**Batas penggunaan.** Ketahanan menunjukkan bagian dari daftar yang masih memenuhi ketiga syarat. Data 2026 sudah dilihat pada versi awal, sehingga masih diperlukan pengujian prospektif pada pekan baru. Konfirmasikan isi kiriman pada dokumen asli. Periksa semua rekomendasi Ringan secara manual. Belum ada bukti penghematan biaya atau kesesuaian suhu penyimpanan.

## Instalasi

Lingkungan acuan memakai Python 3.13 di Windows. Jalankan perintah berikut dari folder yang berisi `requirements.txt`. Instalasi paket pertama memerlukan internet.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py --server.address 127.0.0.1
```

Tiga berkas CSV di `hasil/` dibuat dengan `python evaluasi.py` dari salinan dataset yang disertakan. Jalankan kembali perintah itu bila cara perhitungan berubah. Aplikasi memanfaatkan tabel tersebut agar tidak perlu melatih Ward setiap dibuka. Diagram dan catatan analisis tetap dapat dihasilkan oleh notebook mandiri.

Untuk membuka JupyterLab, jalankan `.\.venv\Scripts\python.exe -m jupyter lab`. Untuk memeriksa model dan dua contoh aplikasi, jalankan `.\.venv\Scripts\python.exe test_proyek.py`. Jika semua paket sudah tersedia pada Python utama, ganti `.\.venv\Scripts\python.exe` dengan `python`.

Berkas CSV unduhan memakai pemisah titik koma dan koma desimal. Kolom n, nA, nB dan nAB menyatakan total pengamatan, pengamatan dengan produk utama, produk pendamping, serta keduanya. Akhiran _uji menandai hasil tahun 2026. Nilai support dan confidence dalam CSV berupa proporsi 0–1.
