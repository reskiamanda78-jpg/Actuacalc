"""ActuaCalc: dashboard Streamlit untuk perhitungan premi asuransi jiwa berjangka.

File ini hanya mengurus tampilan (UI). Seluruh perhitungan ada di folder src/,
dan gaya visual ada di theme.py.
"""

import logging
import math
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import theme
from src.exceptions import ActuarialError
from src.mortality import MAX_AGE, load_mortality_table
from src.premium import calculate_premium
from src.simulation import (
    age_comparison,
    interest_sensitivity,
    portfolio_simulation,
    product_comparison,
    survival_curve,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
st.set_page_config(
    page_title="ActuaCalc",
    page_icon=str(Path(__file__).parent / "assets" / "actuacalc_icon.jpeg"),
    layout="wide"
)
logger = logging.getLogger("actuacalc")

DATA_PATH = Path(__file__).parent / "data" / "mortality.csv"



def format_idr(value: float) -> str:
    """Memformat angka menjadi Rupiah, contoh: Rp 1.234.567.

    Args:
        value: Nilai dalam rupiah.

    Returns:
        str: Teks berformat Rupiah dengan pemisah titik.
    """
    sign = "-" if value < 0 else ""
    return f"{sign}Rp " + f"{abs(value):,.0f}".replace(",", ".")


@st.cache_data
def get_table(path: str) -> pd.DataFrame:
    """Memuat tabel mortalitas dengan cache.

    Args:
        path: Lokasi file CSV.

    Returns:
        pd.DataFrame: Tabel mortalitas tervalidasi.
    """
    return load_mortality_table(path)


def main() -> None:
    """Menjalankan aplikasi ActuaCalc."""
    st.markdown(theme.css(), unsafe_allow_html=True)

    try:
        table = get_table(str(DATA_PATH))
    except ActuarialError as exc:
        st.error(f"Tabel mortalitas tidak dapat dimuat: {exc}")
        st.stop()

    with st.sidebar:
        st.header("Parameter")
        st.caption("Ubah nilai di sini, semua angka dan grafik ikut diperbarui.")
        age = st.number_input("Usia tertanggung (tahun)", 0, 100, 30, 1)
        term = st.number_input("Jangka pertanggungan (tahun)", 1, 100, 20, 1)
        interest_pct = st.number_input("Suku bunga efektif (% per tahun)", 0.0, 30.0, 5.0, 0.25)
        sum_assured = st.number_input(
            "Uang pertanggungan (Rp)", 1_000_000, 100_000_000_000, 100_000_000, 10_000_000
        )
        loading_pct = st.slider("Loading biaya (% dari premi netto)", 0, 100, 20, 5)

        max_term = 100 - int(age) + 1
        if term > max_term:
            st.warning(f"Pada usia {int(age)}, jangka maksimum adalah {max_term} tahun.")

    interest = interest_pct / 100
    loading = loading_pct / 100

    # Banner: kurva survival seumur hidup, dengan masa pertanggungan disorot.
    try:
        full = survival_curve(table, int(age), max(MAX_AGE - int(age), 0))
        art = theme.survival_hero_svg(
            full["age_t"].tolist(), full["survival"].tolist(), int(age), int(term)
        )
    except ActuarialError:
        art = ""
    st.markdown(theme.hero_html(art), unsafe_allow_html=True)

    try:
        result = calculate_premium(table, int(age), int(term), interest, float(sum_assured), loading)
    except ActuarialError as exc:
        st.error(f"Input tidak valid: {exc}")
        st.stop()
    except Exception:  # pencegah crash tak terduga
        logger.exception("Kesalahan tak terduga")
        st.error("Terjadi kesalahan tak terduga. Periksa parameter lalu coba lagi.")
        st.stop()

    st.markdown(
        theme.strip_html(
            [
                {
                    "label": "Premi netto per tahun",
                    "value": format_idr(result.net_premium),
                    "sub": f"dibayar selama {int(term)} tahun",
                    "main": True,
                },
                {
                    "label": "Premi bruto per tahun",
                    "value": format_idr(result.gross_premium),
                    "sub": f"netto ditambah loading {loading_pct}%",
                },
                {
                    "label": "A, nilai sekarang manfaat",
                    "value": f"{result.insurance:.5f}",
                    "sub": "per Rp 1 uang pertanggungan",
                },
                {
                    "label": "ä, anuitas hidup",
                    "value": f"{result.annuity:.5f}",
                    "sub": "nilai sekarang Rp 1 per tahun",
                },
            ]
        ),
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3, tab_prod, tab_sim, tab4 = st.tabs(
        [
            "Kurva Survival",
            "Sensitivitas Bunga",
            "Perbandingan Usia",
            "Perbandingan Produk",
            "Simulasi Portofolio",
            "Ringkasan",
        ]
    )

    with tab1:
        curve = survival_curve(table, int(age), int(term))
        low = float(curve["survival"].min())
        y_floor = max(0.0, math.floor((low - 0.01) * 20) / 20)
        fig = go.Figure(
            go.Scatter(
                x=curve["age_t"], y=curve["survival"], mode="lines+markers",
                line=dict(color=theme.LAGOON, width=2.5),
                marker=dict(size=8, color=theme.LAGOON, line=dict(color="#FFFFFF", width=2)),
                hovertemplate="Usia %{x}<br>Peluang hidup %{y:.2%}<extra></extra>",
            )
        )
        fig.update_xaxes(title="Usia")
        fig.update_yaxes(range=[y_floor, 1.0], tickformat=".0%", title="Peluang hidup ₜpₓ")
        fig.add_annotation(
            x=curve["age_t"].iloc[-1], y=curve["survival"].iloc[-1],
            text=theme.fmt_pct(float(curve["survival"].iloc[-1])),
            showarrow=False, yshift=16, font=dict(size=13, color=theme.INK),
        )
        theme.style_figure(fig, f"Peluang hidup dari usia {int(age)} selama {int(term)} tahun")
        st.plotly_chart(fig, width="stretch")
        if y_floor > 0:
            st.caption(f"Sumbu vertikal dimulai dari {theme.fmt_pct(y_floor, 0)} agar penurunannya terlihat.")

    with tab2:
        rates = [r / 100 for r in range(0, 11)]
        sens = interest_sensitivity(table, int(age), int(term), float(sum_assured), rates)
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=sens["interest"] * 100, y=sens["net_premium"], mode="lines+markers",
                line=dict(color=theme.LAGOON, width=2.5),
                marker=dict(size=8, color=theme.LAGOON, line=dict(color="#FFFFFF", width=2)),
                hovertemplate="Bunga %{x:.0f}%<br>Premi netto Rp %{y:,.0f}<extra></extra>",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[interest_pct], y=[result.net_premium], mode="markers+text",
                marker=dict(size=14, color=theme.EMBER, line=dict(color="#FFFFFF", width=2)),
                text=["Skenario Anda"], textposition="top right",
                textfont=dict(color=theme.EMBER, size=13),
                hovertemplate="Bunga %{x:.2f}%<br>Premi netto Rp %{y:,.0f}<extra></extra>",
            )
        )
        fig.update_xaxes(title="Suku bunga efektif (% per tahun)", ticksuffix="%")
        fig.update_yaxes(title="Premi netto per tahun (Rp)", tickformat=",.0f")
        theme.style_figure(fig, "Premi netto turun saat suku bunga naik")
        st.plotly_chart(fig, width="stretch")
        st.caption("Semakin tinggi suku bunga, semakin kecil nilai sekarang manfaat, sehingga premi turun.")

    with tab3:
        ages = [a for a in range(20, 61, 5) if a + int(term) - 1 <= 100]
        if ages:
            comp = age_comparison(table, ages, int(term), interest, float(sum_assured))
            fig = go.Figure(
                go.Bar(
                    x=comp["age"], y=comp["net_premium"], marker_color=theme.LAGOON,
                    texttemplate="%{y:,.0f}", textposition="outside", cliponaxis=False,
                    textfont=dict(size=11),
                    hovertemplate="Usia masuk %{x}<br>Premi netto Rp %{y:,.0f}<extra></extra>",
                )
            )
            fig.update_xaxes(title="Usia masuk (tahun)", type="category")
            fig.update_yaxes(title="Premi netto per tahun (Rp)", tickformat=",.0f")
            theme.style_figure(fig, f"Premi netto menurut usia masuk (jangka {int(term)} tahun)")
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("Jangka terlalu panjang untuk membandingkan usia 20-60.")

    with tab_prod:
        try:
            prod = product_comparison(table, int(age), int(term), interest, float(sum_assured), loading)
        except ActuarialError as exc:
            st.warning(f"Perbandingan produk tidak tersedia: {exc}")
        else:
            use_log = st.toggle(
                "Skala logaritmik",
                help="Berguna agar premi berjangka yang kecil tetap terlihat di samping dwiguna.",
            )
            fig = go.Figure(
                go.Bar(
                    x=prod["product"], y=prod["net_premium"],
                    marker_color=[theme.PRODUCT_COLORS[p] for p in prod["product"]],
                    text=[format_idr(v) for v in prod["net_premium"]],
                    textposition="outside", cliponaxis=False,
                    hovertemplate="%{x}<br>Premi netto Rp %{y:,.0f}<extra></extra>",
                )
            )
            fig.update_xaxes(title="")
            fig.update_yaxes(title="Premi netto per tahun (Rp)", tickformat=",.0f")
            if use_log:
                fig.update_yaxes(type="log")
            theme.style_figure(fig, f"Premi netto tahunan menurut produk (usia {int(age)})")
            st.plotly_chart(fig, width="stretch")
            table_view = pd.DataFrame(
                {
                    "Produk": prod["product"],
                    "Lama bayar premi (tahun)": prod["years"],
                    "Premi netto / tahun": [format_idr(v) for v in prod["net_premium"]],
                    "Premi bruto / tahun": [format_idr(v) for v in prod["gross_premium"]],
                }
            )
            st.dataframe(table_view, hide_index=True, width="stretch")
            st.caption(
                "Berjangka: manfaat hanya jika meninggal dalam jangka. Dwiguna: manfaat jika meninggal "
                "atau hidup sampai akhir jangka, sehingga lebih mahal. Seumur hidup: perlindungan dan "
                "pembayaran premi sampai usia 100."
            )

    with tab_sim:
        st.caption(
            "Simulasi Monte Carlo produk berjangka: setiap polis dibangkitkan secara acak apakah "
            "meninggal (dan kapan) atau bertahan. Nilai positif = perusahaan rugi, negatif = untung."
        )
        s1, s2, s3, s4 = st.columns(4)
        n_policies = s1.slider("Jumlah polis", 100, 5000, 1000, 100)
        n_sims = s2.slider("Jumlah simulasi", 100, 1000, 500, 100)
        premium_type = s3.radio("Premi yang dipakai", ["Netto", "Bruto"], horizontal=True)
        seed = s4.number_input("Seed acak", 0, 9999, 42, 1)
        premium = result.net_premium if premium_type == "Netto" else result.gross_premium
        try:
            sims = portfolio_simulation(
                table, int(age), int(term), interest, float(sum_assured),
                premium, int(n_policies), int(n_sims), int(seed),
            )
        except ActuarialError as exc:
            st.warning(f"Simulasi tidak tersedia: {exc}")
        else:
            m1, m2, m3 = st.columns(3)
            m1.metric("Rata-rata kerugian / polis", format_idr(sims.mean() / n_policies))
            m2.metric("Simpangan baku / polis", format_idr(sims.std() / n_policies))
            m3.metric("Peluang portofolio rugi", f"{(sims > 0).mean() * 100:.1f}%")
            fig = go.Figure(
                go.Histogram(
                    x=sims, nbinsx=40,
                    marker=dict(color=theme.LAGOON, line=dict(color="#FFFFFF", width=1)),
                    hovertemplate="Kerugian sekitar Rp %{x:,.0f}<br>%{y} simulasi<extra></extra>",
                )
            )
            fig.add_vline(x=0, line=dict(color=theme.INK, width=2, dash="dash"))
            fig.add_vline(x=float(sims.mean()), line=dict(color=theme.EMBER, width=2))
            fig.add_annotation(
                x=0, y=1, yref="paper", text="Impas (0)", showarrow=False,
                yshift=14, font=dict(color=theme.INK, size=12),
            )
            fig.add_annotation(
                x=float(sims.mean()), y=1, yref="paper", text="Rata-rata", showarrow=False,
                yshift=32, font=dict(color=theme.EMBER, size=12),
            )
            fig.update_xaxes(title="Kerugian portofolio, nilai sekarang (Rp); positif = rugi", tickformat=",.0f")
            fig.update_yaxes(title="Jumlah simulasi")
            theme.style_figure(fig, f"Sebaran hasil portofolio ({n_policies} polis, {n_sims} simulasi)")
            fig.update_layout(margin=dict(t=88))
            st.plotly_chart(fig, width="stretch")
            st.caption(
                "Dengan premi netto, rata-rata kerugian mendekati 0 (prinsip ekuivalensi), tetapi "
                "peluang rugi sekitar 50%. Loading pada premi bruto membuat perusahaan rata-rata untung. "
                "Makin banyak polis, sebaran makin sempit (hukum bilangan besar)."
            )

    with tab4:
        summary = pd.DataFrame(
            {
                "Parameter": [
                    "Usia", "Jangka (tahun)", "Suku bunga", "Uang pertanggungan",
                    "ä", "A", "Premi netto / tahun", "Loading", "Premi bruto / tahun",
                ],
                "Nilai": [
                    str(int(age)), str(int(term)), f"{interest_pct:.2f}%", format_idr(sum_assured),
                    f"{result.annuity:.5f}", f"{result.insurance:.5f}",
                    format_idr(result.net_premium), f"{loading_pct}%", format_idr(result.gross_premium),
                ],
            }
        )
        st.dataframe(summary, hide_index=True, width="stretch")
        st.download_button(
            "Unduh ringkasan (CSV)", summary.to_csv(index=False).encode("utf-8"),
            file_name="ringkasan_premi.csv", mime="text/csv",
        )


main()
