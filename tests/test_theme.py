"""Unit test untuk komponen tampilan di theme.py."""

import sys
from pathlib import Path

import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import theme  # noqa: E402


def test_fmt_pct_uses_decimal_comma():
    assert theme.fmt_pct(0.979) == "97,9%"
    assert theme.fmt_pct(0.5, 0) == "50%"


def test_css_has_no_unresolved_tokens():
    out = theme.css()
    assert out.startswith("<style>") and out.endswith("</style>")
    assert "__" not in out


def test_hero_svg_contains_curve_and_label():
    ages = list(range(30, 101))
    survival = [max(0.0, 1.0 - 0.0001 * (a - 30) ** 2) for a in ages]
    svg = theme.survival_hero_svg(ages, survival, 30, 20)
    assert svg.startswith("<svg") and svg.endswith("</svg>")
    assert 'role="img"' in svg and "masih hidup di usia 50" in svg


def test_hero_svg_handles_short_or_mismatched_data():
    assert theme.survival_hero_svg([100], [1.0], 100, 5) == ""
    assert theme.survival_hero_svg([30, 31], [1.0], 30, 1) == ""


def test_hero_svg_clamps_term_beyond_data():
    svg = theme.survival_hero_svg([90, 91, 92], [1.0, 0.8, 0.5], 90, 50)
    assert "usia 92" in svg


def test_strip_html_escapes_and_marks_main():
    html = theme.strip_html([{"label": "A <b>", "value": "1", "sub": "x", "main": True}])
    assert "ac-fig-main" in html and "&lt;b&gt;" in html


def test_style_figure_applies_theme():
    fig = theme.style_figure(go.Figure(go.Bar(x=["a"], y=[1])), "Judul")
    assert fig.layout.title.text == "Judul"
    assert fig.layout.paper_bgcolor == theme.SHEET
