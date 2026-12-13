# ActuaCalc: Kalkulator Premi Asuransi Jiwa Berjangka

Proyek akhir mata kuliah Algoritma dan Pemrograman dengan Python.
Aplikasi Streamlit untuk menghitung premi netto dan bruto asuransi jiwa berjangka (term life).

## Cara menjalankan

```bash
pip install -r requirements.txt
streamlit run app.py
```

Menjalankan test:

```bash
python -m pytest tests -q
```

## Struktur proyek

```
proyek_aktuaria/
├── app.py              # UI Streamlit (tanpa logic perhitungan)
├── theme.py            # tema visual: warna, CSS, banner, gaya grafik
├── .streamlit/
│   └── config.toml     # tema dasar Streamlit (folder tersembunyi)
├── requirements.txt
├── README.md
├── data/
│   └── mortality.csv   # tabel mortalitas ilustrasi (Gompertz-Makeham)
├── src/
│   ├── exceptions.py   # hierarki ActuarialError
│   ├── financial.py    # diskonto & validasi suku bunga
│   ├── mortality.py    # load tabel, ₜpₓ, ₜ|qₓ
│   ├── premium.py      # ä, A, premi netto & bruto
│   └── simulation.py   # sensitivitas, kurva survival, perbandingan produk, Monte Carlo
└── tests/
    ├── test_premium.py
    ├── test_features.py
    └── test_theme.py
```

## Fitur

- Perhitungan premi netto dan bruto asuransi jiwa berjangka dengan sidebar interaktif dan validasi.
- Visualisasi: kurva survival, sensitivitas suku bunga, perbandingan usia, tabel ringkasan (unduh CSV).
- **Perbandingan produk**: berjangka, dwiguna (endowment), dan seumur hidup pada usia yang sama.
- **Simulasi portofolio Monte Carlo**: menunjukkan bahwa premi netto "adil" (rata-rata kerugian ≈ 0),
  peluang rugi, dan manfaat loading pada premi bruto.

Tampilan memakai font Bricolage Grotesque dari Google Fonts, jadi butuh koneksi internet.
Tanpa internet, aplikasi tetap berjalan dengan font bawaan sistem.

## Rumus

| Besaran | Rumus |
|---|---|
| Faktor diskonto | v = 1 / (1 + i) |
| Anuitas hidup awal | ä = Σ vᵗ · ₜpₓ, t = 0..n-1 |
| Asuransi berjangka | A = Σ vᵗ⁺¹ · ₜ\|qₓ, t = 0..n-1 |
| Premi netto | P = (A / ä) × SA |
| Premi bruto | P × (1 + loading) |
| Asuransi dwiguna | A = Σ vᵗ⁺¹ · ₜ\|qₓ + vⁿ · ₙpₓ |
| Seumur hidup | seperti berjangka, dengan n = 101 − usia (sampai usia 100) |

## Asumsi

- Tabel mortalitas **ilustrasi** (hukum Gompertz-Makeham, μ = 0,0005 + 0,00002·1,10ˣ), bukan tabel resmi.
  Untuk tabel resmi (misalnya TMI), ganti `data/mortality.csv` dengan kolom `age` dan `qx`.
- Premi dibayar di awal tahun, manfaat kematian dibayar di akhir tahun kematian.
- Suku bunga tetap sepanjang masa pertanggungan; loading dihitung sebagai persentase dari premi netto.

## Penanganan error

Semua input divalidasi dan melempar exception spesifik (`InvalidAgeError`, `InvalidTermError`,
`InvalidInterestError`, `InvalidSumAssuredError`, `MortalityTableError`). Aplikasi menampilkan
`st.error` atau `st.warning` yang ramah dan tidak crash.
