"""Tema visual ActuaCalc: palet warna, CSS, komponen HTML, dan gaya grafik.

Modul ini hanya mengurus tampilan. Tidak ada perhitungan aktuaria di sini.
"""

from html import escape

import plotly.graph_objects as go

# Palet. Warna kategori (LAGOON, EMBER, INDIGO) sudah divalidasi untuk
# kontras dan pembeda buta warna pada latar putih.
INK = "#10283A"
PAPER = "#EDF1F4"
SHEET = "#FFFFFF"
RULE = "#D5DEE5"
GRID = "#E6ECF0"
MUTED = "#566B7A"
LAGOON = "#0A8CA3"
EMBER = "#C26A00"
INDIGO = "#5B5FC7"

PRODUCT_COLORS = {"Berjangka": LAGOON, "Dwiguna": EMBER, "Seumur hidup": INDIGO}
FONT_STACK = '"Bricolage Grotesque", "Segoe UI", system-ui, sans-serif'

_CSS_TEMPLATE = """
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400..800&display=swap');
html, body, .stApp, [class*="st-"], button, input { font-family: __FONT__; }
[data-testid="stIconMaterial"], span[class*="material-symbols"], .material-icons {
  font-family: "Material Symbols Rounded", "Material Icons" !important; }
.stApp { background: __PAPER__; color: __INK__; }
.block-container { max-width: 1180px; padding-top: 1.5rem; padding-bottom: 3rem; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stAppDeployButton"], .stDeployButton { display: none; }
[data-testid="stSidebar"] { background: #E3EAF0; border-right: 1px solid __RULE__; }
[data-testid="stSidebar"] h2 { font-size: 1.15rem; font-weight: 700; letter-spacing: -0.01em; }

.ac-hero { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.05fr); gap: 2rem;
  align-items: center; background: __INK__; color: #FFFFFF; border-radius: 6px; padding: 2.25rem 2.5rem; }
.ac-title { font-size: clamp(2.5rem, 5vw, 3.7rem); font-weight: 800; letter-spacing: -0.035em; line-height: 1; }
.ac-tagline { font-size: 1.25rem; font-weight: 500; color: #B9E4EE; margin: 0.6rem 0 1rem; }
.ac-hero p { margin: 0 0 0.6rem; max-width: 33rem; line-height: 1.5; }
.ac-desc { color: #D3DFE7; font-size: 1rem; }
.ac-note { color: #8FA8B8; font-size: 0.85rem; }
.ac-art svg { width: 100%; height: auto; display: block; }

.ac-strip { display: grid; grid-template-columns: 1.5fr 1fr 1fr 1fr; background: __SHEET__;
  border: 1px solid __RULE__; border-top: 4px solid __LAGOON__; margin: 1rem 0 1.5rem; }
.ac-fig { padding: 1.1rem 1.4rem; border-left: 1px solid __RULE__; display: flex; flex-direction: column; gap: 0.2rem; }
.ac-fig:first-child { border-left: none; }
.ac-label { font-size: 0.88rem; color: __MUTED__; font-weight: 500; }
.ac-value { font-size: 1.85rem; font-weight: 700; letter-spacing: -0.02em; line-height: 1.15;
  font-variant-numeric: tabular-nums; }
.ac-fig-main .ac-value { font-size: 2.6rem; color: __LAGOON__; }
.ac-sub { font-size: 0.82rem; color: __MUTED__; }

.stTabs [data-baseweb="tab-list"] { gap: 0.25rem; border-bottom: 1px solid __RULE__; }
.stTabs button[data-baseweb="tab"] { height: 2.8rem; padding: 0 1rem; background: transparent; }
.stTabs button[data-baseweb="tab"] p { font-weight: 600; font-size: 0.95rem; color: __MUTED__; }
.stTabs button[data-baseweb="tab"][aria-selected="true"] p { color: __INK__; }
.stTabs [data-baseweb="tab-highlight"] { background-color: __LAGOON__; height: 3px; }
.stTabs [data-baseweb="tab-border"] { display: none; }
.stTabs [data-baseweb="tab-panel"] { background: __SHEET__; border: 1px solid __RULE__; border-top: none;
  padding: 1.25rem 1.5rem 1.5rem; }

[data-testid="stMetric"] { border-top: 2px solid __INK__; padding-top: 0.6rem; }
[data-testid="stMetricLabel"] p { color: __MUTED__; font-weight: 500; }
[data-testid="stMetricValue"] { font-weight: 700; font-variant-numeric: tabular-nums; }

@media (max-width: 800px) {
  .ac-hero { grid-template-columns: 1fr; padding: 1.5rem; }
  .ac-strip { grid-template-columns: 1fr 1fr; }
  .ac-fig-main { grid-column: 1 / -1; }
  .ac-fig { border-left: none; border-top: 1px solid __RULE__; }
  .ac-fig:first-child { border-top: none; }
}
"""

_TOKENS = {
    "FONT": FONT_STACK, "PAPER": PAPER, "INK": INK, "RULE": RULE,
    "SHEET": SHEET, "LAGOON": LAGOON, "MUTED": MUTED,
}


def css() -> str:
    """Membuat blok ``<style>`` global untuk seluruh aplikasi.

    Returns:
        str: Tag style siap disuntik lewat ``st.markdown(..., unsafe_allow_html=True)``.
    """
    out = _CSS_TEMPLATE
    for key, value in _TOKENS.items():
        out = out.replace(f"__{key}__", value)
    return "<style>" + " ".join(out.split()) + "</style>"


def fmt_pct(value: float, digits: int = 1) -> str:
    """Memformat desimal menjadi persen berkoma Indonesia, contoh 0,979 menjadi '97,9%'.

    Args:
        value: Nilai desimal (0.979 berarti 97,9%).
        digits: Jumlah angka di belakang koma.

    Returns:
        str: Teks persen.
    """
    return f"{value * 100:.{digits}f}".replace(".", ",") + "%"


def survival_hero_svg(ages: list[int], survival: list[float], start_age: int, term: int) -> str:
    """Menggambar kurva survival seumur hidup sebagai ilustrasi banner.

    Bagian kurva yang berada dalam masa pertanggungan disorot, dan titik
    akhirnya diberi label peluang hidup.

    Args:
        ages: Usia pada setiap titik (urut naik).
        survival: Peluang hidup ₜpₓ pada setiap usia (0 sampai 1).
        start_age: Usia masuk tertanggung.
        term: Jangka pertanggungan (tahun).

    Returns:
        str: Markup SVG, atau string kosong bila data kurang dari dua titik.
    """
    if len(ages) < 2 or len(ages) != len(survival):
        return ""
    w, h, pl, pr, pt, pb = 480, 220, 40, 14, 18, 30
    a0, a1 = ages[0], ages[-1]

    def px(age: float) -> float:
        return pl + (age - a0) / (a1 - a0) * (w - pl - pr)

    def py(p: float) -> float:
        return pt + (1.0 - p) * (h - pt - pb)

    idx_end = min(max(term, 1), len(ages) - 1)
    full = " ".join(f"{'M' if i == 0 else 'L'}{px(a):.1f},{py(s):.1f}" for i, (a, s) in enumerate(zip(ages, survival)))
    inside = " ".join(
        f"{'M' if i == 0 else 'L'}{px(ages[i]):.1f},{py(survival[i]):.1f}" for i in range(idx_end + 1)
    )
    x_start, x_end, y_end = px(ages[0]), px(ages[idx_end]), py(survival[idx_end])
    grid = "".join(
        f'<line x1="{pl}" x2="{w - pr}" y1="{py(p):.1f}" y2="{py(p):.1f}" stroke="#FFFFFF" stroke-opacity="0.12"/>'
        f'<text x="{pl - 8}" y="{py(p) + 4:.1f}" text-anchor="end" font-size="11" fill="#8FA8B8">{int(p * 100)}%</text>'
        for p in (0.0, 0.5, 1.0)
    )
    anchor = "end" if x_end > w * 0.6 else "start"
    dx = -10 if anchor == "end" else 10
    label = f"{fmt_pct(survival[idx_end])} masih hidup di usia {ages[idx_end]}"
    aria = escape(f"Kurva peluang hidup dari usia {a0} sampai {a1}; masa pertanggungan {term} tahun")
    return (
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{aria}" xmlns="http://www.w3.org/2000/svg">'
        f"{grid}"
        f'<rect x="{x_start:.1f}" y="{pt}" width="{max(x_end - x_start, 1):.1f}" height="{h - pt - pb}" fill="#0A8CA3" fill-opacity="0.2"/>'
        f'<path d="{full}" fill="none" stroke="#5F8DA0" stroke-width="2"/>'
        f'<path d="{inside}" fill="none" stroke="#6FD8EC" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="{x_end:.1f}" cy="{y_end:.1f}" r="5" fill="#6FD8EC" stroke="{INK}" stroke-width="2"/>'
        f'<text x="{x_end + dx:.1f}" y="{y_end - 12:.1f}" text-anchor="{anchor}" font-size="12.5" font-weight="600" fill="#FFFFFF">{escape(label)}</text>'
        f'<text x="{x_start + 6:.1f}" y="{h - pb - 8}" font-size="11" fill="#B9E4EE">masa pertanggungan</text>'
        f'<text x="{pl}" y="{h - 8}" font-size="11" fill="#8FA8B8">usia {a0}</text>'
        f'<text x="{w - pr}" y="{h - 8}" text-anchor="end" font-size="11" fill="#8FA8B8">usia {a1}</text>'
        "</svg>"
    )


def hero_html(art_svg: str) -> str:
    """Membuat banner judul aplikasi.

    Args:
        art_svg: Markup SVG ilustrasi (boleh kosong).

    Returns:
        str: Markup HTML satu baris (tanpa indentasi agar aman untuk Markdown).
    """
    return (
        '<div class="ac-hero"><div>'
        '<div class="ac-title" role="heading" aria-level="1">ActuaCalc</div>'
        '<div class="ac-tagline">Kalkulator premi asuransi jiwa berjangka</div>'
        '<p class="ac-desc">Hitung premi tahunan dari tabel mortalitas, bandingkan jenis produk, '
        "dan uji hasilnya lewat simulasi portofolio.</p>"
        '<p class="ac-note">Tabel mortalitas bersifat ilustrasi. Premi netto: '
        "P&nbsp;=&nbsp;(A&nbsp;/&nbsp;ä)&nbsp;×&nbsp;Uang&nbsp;Pertanggungan.</p>"
        f'</div><div class="ac-art">{art_svg}</div></div>'
    )


def strip_html(figures: list[dict]) -> str:
    """Membuat strip angka utama bergaya laporan.

    Args:
        figures: Daftar dict berisi ``label``, ``value``, ``sub`` (teks),
            dan ``main`` (bool, angka utama diberi penekanan).

    Returns:
        str: Markup HTML satu baris.
    """
    cells = []
    for fig in figures:
        cls = "ac-fig ac-fig-main" if fig.get("main") else "ac-fig"
        cells.append(
            f'<div class="{cls}"><span class="ac-label">{escape(fig["label"])}</span>'
            f'<span class="ac-value">{escape(fig["value"])}</span>'
            f'<span class="ac-sub">{escape(fig["sub"])}</span></div>'
        )
    return '<div class="ac-strip">' + "".join(cells) + "</div>"


def style_figure(fig: go.Figure, title: str, height: int = 400) -> go.Figure:
    """Menerapkan gaya grafik seragam pada figure Plotly.

    Args:
        fig: Figure yang akan dirapikan.
        title: Judul grafik (rata kiri).
        height: Tinggi grafik dalam piksel.

    Returns:
        go.Figure: Figure yang sama setelah diberi gaya.
    """
    fig.update_layout(
        title=dict(text=title, x=0, xanchor="left", font=dict(size=17, color=INK)),
        font=dict(family=FONT_STACK, size=13, color=INK),
        paper_bgcolor=SHEET,
        plot_bgcolor=SHEET,
        height=height,
        margin=dict(l=10, r=10, t=64, b=10),
        separators=",.",
        hoverlabel=dict(bgcolor=INK, font=dict(color="#FFFFFF", family=FONT_STACK), bordercolor=INK),
        showlegend=False,
        bargap=0.35,
    )
    fig.update_xaxes(showgrid=False, linecolor=RULE, ticks="outside", tickcolor=RULE, title_font=dict(color=MUTED))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor="rgba(0,0,0,0)", title_font=dict(color=MUTED))
    try:
        fig.update_traces(marker_cornerradius=4, selector=dict(type="bar"))
    except ValueError:  # versi Plotly lama tanpa sudut membulat
        pass
    return fig
