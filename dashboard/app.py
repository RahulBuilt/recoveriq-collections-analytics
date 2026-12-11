"""RecoverIQ - Collections Portfolio Intelligence.

Streamlit dashboard over pre-aggregated outputs of the PostgreSQL analytics layer
(see ../sql). Every number on every page comes from a CSV exported from an
`analytics.*` view; nothing is computed from raw loan rows here.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# --------------------------------------------------------------------------- #
# Setup
# --------------------------------------------------------------------------- #
DATA = Path(__file__).parent / "data"
REPO_URL = "https://github.com/RahulBuilt/recoveriq-collections-analytics"

st.set_page_config(
    page_title="RecoverIQ | Collections Portfolio Intelligence",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Colour roles (validated categorical pair: blue = loss metrics, orange = recovery metrics)
BLUE = "#257de0"
ORANGE = "#f47230"
MUTED = "#c9ced6"          # de-emphasised marks
SCOPE_FILL = "#cce3fd"     # light blue band
BLUE_RAMP = [[0.0, "#cce3fd"], [0.25, "#84b9f3"], [0.5, "#338ced"], [0.75, "#1b64be"], [1.0, "#0e3d7e"]]
INK = "#191919"
INK_2 = "#666666"
GRID = "#eceef1"
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Roboto, Helvetica, Arial, sans-serif"

GRADES = list("ABCDEFG")
DTI_ORDER = ["00-10", "10-20", "20-30", "30+"]
FICO_ORDER = ["660-699", "700-739", "740+"]
DIMENSIONS = {
    "grade": "Loan grade",
    "dti_band": "Debt-to-income band",
    "fico_band": "FICO band",
    "term": "Loan term",
    "purpose": "Loan purpose",
    "state": "State",
    "home_ownership": "Home ownership",
}
NATURAL_ORDER = {
    "grade": GRADES,
    "dti_band": DTI_ORDER,
    "fico_band": FICO_ORDER,
    "term": ["36 months", "60 months"],
}

ACCENT = "#F59A23"
NAVY = "#10174A"
NAVY_2 = "#1A2260"
CANVAS = "#F2F4F8"
LINE = "#E3E7EF"


def _icon(path: str) -> str:
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
           "stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>" + path + "</svg>")
    return 'url("data:image/svg+xml;utf8,' + svg + '")'


NAV_ICONS = [
    _icon("<path d='M4 20V10M10 20V4M16 20v-7M22 20H2'/>"),
    _icon("<path d='M3 17l5-5 4 4 8-9'/><path d='M15 7h5v5'/>"),
    _icon("<rect x='3' y='3' width='7' height='7' rx='1.5'/><rect x='14' y='3' width='7' height='7' rx='1.5'/>"
          "<rect x='3' y='14' width='7' height='7' rx='1.5'/><rect x='14' y='14' width='7' height='7' rx='1.5'/>"),
    _icon("<path d='M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0'/><circle cx='16' cy='6' r='2'/>"
          "<circle cx='10' cy='12' r='2'/><circle cx='18' cy='18' r='2'/>"),
    _icon("<path d='M6 3h9l4 4v14H6z'/><path d='M14 3v5h5M9 13h7M9 17h7'/>"),
]
nav_icon_css = "\n".join(
    f"  [data-testid='stSidebar'] [data-testid='stRadioGroup'] > div:nth-of-type({i + 1}) label::before "
    f"{{ -webkit-mask-image: {ic}; mask-image: {ic}; }}" for i, ic in enumerate(NAV_ICONS)
)

st.markdown(
    f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');
  html, body, .stApp, [data-testid="stAppViewContainer"], .stMarkdown, p, label, input, button, textarea, select {{
      font-family: 'Manrope', {FONT} !important; }}
  .stApp {{ background: {CANVAS}; }}
  #MainMenu, footer {{ visibility: hidden; }}
  [data-testid="stAppDeployButton"], [data-testid="stMainMenu"] {{ display: none; }}
  header[data-testid="stHeader"] {{ background: transparent; height: 2.2rem; }}
  .block-container {{ padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1240px; }}

  /* ---------- sidebar ---------- */
  [data-testid="stSidebar"] {{ background: {NAVY}; border-right: none; width: 288px !important; min-width: 288px !important; }}
  [data-testid="stSidebar"] > div:first-child {{ background: {NAVY}; }}
  [data-testid="stSidebarHeader"] {{ height: 0; min-height: 0; padding: 0; margin: 0; }}
  [data-testid="stSidebarCollapseButton"] {{ position: absolute; top: 10px; right: 10px; z-index: 5; }}
  [data-testid="stSidebarCollapseButton"] button, [data-testid="stSidebarCollapseButton"] svg {{ color: #8f98d1 !important; }}
  [data-testid="stSidebarUserContent"] {{ padding: 1.5rem 1rem 1rem 1rem !important; }}
  [data-testid="stSidebarContent"] {{ padding: 0 !important; }}
  [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{ gap: 0.4rem; }}

  .brandbox {{ display: flex; align-items: center; gap: 14px; padding: 6px 8px 26px 8px; }}
  .logo {{ width: 54px; height: 54px; border-radius: 16px; flex: none;
          background: linear-gradient(145deg, #FFB547 0%, {ACCENT} 55%, #E9830C 100%);
          display: flex; align-items: center; justify-content: center;
          box-shadow: 0 8px 20px rgba(245,154,35,.35); }}
  .wordmark {{ font-size: 1.85rem; font-weight: 800; color: #fff; letter-spacing: -0.03em; line-height: 1; }}
  .wordmark span {{ color: {ACCENT}; }}
  .wm-sub {{ font-size: .66rem; color: #8f98d1; letter-spacing: .1em; white-space: nowrap; text-transform: uppercase; margin-top: 7px; font-weight: 600; }}
  .navlabel {{ font-size: .66rem; color: #6f79b8; letter-spacing: .16em; text-transform: uppercase; font-weight: 700;
              padding: 4px 12px 8px 12px; }}

  [data-testid="stSidebar"] [data-testid="stRadioGroup"] {{ gap: 4px; }}
  [data-testid="stSidebar"] [data-testid="stRadioGroup"], [data-testid="stSidebar"] [data-testid="stRadioGroup"] > div,
  [data-testid="stSidebar"] [data-testid="stRadio"] {{ width: 100% !important; max-width: 100% !important; }}
  [data-testid="stSidebar"] label[data-testid="stRadioOption"] > div, [data-testid="stSidebar"] label[data-testid="stRadioOption"] [data-testid="stMarkdownContainer"] {{ width: auto; max-width: none; }}
  [data-testid="stSidebar"] label[data-testid="stRadioOption"] {{
      position: relative; display: flex; align-items: center; gap: 14px; padding: 12px 14px; border-radius: 12px;
      cursor: pointer; transition: background .15s; margin: 0; width: 100%; }}
  [data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:first-child {{ display: none; }}
  [data-testid="stSidebar"] label[data-testid="stRadioOption"]::before {{
      content: ""; width: 20px; height: 20px; flex: none; background-color: #8f98d1;
      -webkit-mask-repeat: no-repeat; mask-repeat: no-repeat; -webkit-mask-position: center; mask-position: center;
      -webkit-mask-size: contain; mask-size: contain; }}
  [data-testid="stSidebar"] label[data-testid="stRadioOption"] p {{ color: #aab2e0 !important; font-size: .95rem; font-weight: 600; margin: 0; white-space: nowrap; }}
  [data-testid="stSidebar"] label[data-testid="stRadioOption"]:hover {{ background: {NAVY_2}; }}
  [data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] {{ background: {NAVY_2}; }}
  [data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"]::before {{ background-color: {ACCENT}; }}
  [data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] p {{ color: {ACCENT} !important; font-weight: 700; }}
  [data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"]::after {{
      content: ""; position: absolute; right: -26px; top: 8px; bottom: 8px; width: 5px; border-radius: 4px 0 0 4px; background: {ACCENT}; }}
{nav_icon_css}

  .side-foot {{ position: fixed; bottom: 18px; left: 16px; width: 256px; }}
  .side-foot .rule {{ height: 1px; background: #232c70; margin: 0 4px 14px 4px; }}
  .side-foot a {{ display: flex; align-items: center; gap: 10px; color: #aab2e0 !important; text-decoration: none;
                 font-size: .88rem; font-weight: 600; padding: 8px 12px; border-radius: 10px; }}
  .side-foot a:hover {{ background: {NAVY_2}; color: #fff !important; }}
  .author {{ display: flex; align-items: center; gap: 12px; padding: 12px; margin-top: 8px; background: {NAVY_2}; border-radius: 14px; }}
  .avatar {{ width: 38px; height: 38px; border-radius: 50%; background: {ACCENT}; color: {NAVY}; font-weight: 800;
            display: flex; align-items: center; justify-content: center; font-size: .86rem; flex: none; }}
  .author .n {{ color: #fff; font-size: .86rem; font-weight: 700; line-height: 1.2; }}
  .author .r {{ color: #8f98d1; font-size: .72rem; margin-top: 2px; }}

  /* ---------- page header ---------- */
  .ph {{ display: flex; justify-content: space-between; align-items: flex-end; gap: 24px; margin: 0 0 1.3rem 0; }}
  .ph .eyebrow {{ font-size: .74rem; letter-spacing: .16em; text-transform: uppercase; color: {ACCENT}; font-weight: 800; margin-bottom: 8px; }}
  .ph h1 {{ font-size: 2.05rem; font-weight: 800; letter-spacing: -0.03em; color: {INK}; margin: 0; padding: 0; line-height: 1.12; }}
  .ph p  {{ font-size: .95rem; color: #5b6478; margin: 8px 0 0 0; max-width: 760px; line-height: 1.5; }}
  .chips {{ align-self: flex-start; padding-top: 28px; display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }}
  .chip {{ background: #fff; border: 1px solid {LINE}; border-radius: 999px; padding: 6px 13px; font-size: .76rem; font-weight: 700; color: {NAVY}; white-space: nowrap; }}

  /* ---------- KPI strip ---------- */
  .strip {{ display: flex; background: #fff; border: 1px solid {LINE}; border-radius: 18px; padding: 6px 0; margin-bottom: 1rem; }}
  .strip .cell {{ flex: 1; padding: 18px 26px 16px 26px; position: relative; min-width: 0; }}
  .strip .cell + .cell::before {{ content: ""; position: absolute; left: 0; top: 18px; bottom: 18px; width: 1px; background: {LINE}; }}
  .strip .top {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }}
  .strip .value {{ font-size: 2rem; font-weight: 800; color: {INK}; letter-spacing: -0.03em; line-height: 1.1; }}
  .strip .label {{ font-size: .88rem; color: #3a4357; font-weight: 600; margin-top: 6px; }}
  .strip .sub {{ font-size: .78rem; color: #7a8397; margin-top: 12px; line-height: 1.4; display: flex; gap: 7px; align-items: center; }}
  .strip .dot {{ width: 8px; height: 8px; border-radius: 50%; flex: none; }}
  .ico {{ width: 42px; height: 42px; border-radius: 12px; display: flex; align-items: center; justify-content: center; flex: none;
         box-shadow: 0 2px 6px rgba(16,23,74,.08); }}

  /* ---------- ticker ---------- */
  .ticker {{ display: flex; align-items: center; background: {NAVY}; border-radius: 18px; padding: 20px 28px; gap: 28px;
            margin-bottom: 1rem; background-image: radial-gradient(circle at 100% 0, rgba(245,154,35,.22), transparent 45%); }}
  .ticker .t {{ flex: 1; }}
  .ticker .big {{ font-size: 1.9rem; font-weight: 800; color: {ACCENT}; letter-spacing: -0.03em; line-height: 1.1; }}
  .ticker .txt {{ font-size: .86rem; color: #c3c9ee; margin-top: 4px; line-height: 1.4; }}
  .ticker .sep {{ width: 1px; align-self: stretch; background: #2c3680; }}

  /* ---------- panels ---------- */
  [class*="st-key-panel_"] {{ background: #fff; border: 1px solid {LINE} !important; border-radius: 18px !important;
                              padding: 14px 16px 10px 16px; }}
  .ptitle {{ font-size: 1.08rem; font-weight: 800; color: {INK}; letter-spacing: -0.01em; margin: 4px 0 2px 0; }}
  .pnote {{ font-size: .83rem; color: #6b7488; margin: 0 0 4px 0; line-height: 1.45; }}
  .fine {{ font-size: .78rem; color: #6b7488; margin-top: 6px; line-height: 1.45; }}

  /* ---------- findings ---------- */
  .finds {{ display: flex; background: #fff; border: 1px solid {LINE}; border-radius: 18px; margin-top: 1rem; }}
  .finds .f {{ flex: 1; padding: 22px 26px; position: relative; }}
  .finds .f + .f::before {{ content: ""; position: absolute; left: 0; top: 22px; bottom: 22px; width: 1px; background: {LINE}; }}
  .finds .num {{ font-size: 2.3rem; font-weight: 800; color: {ACCENT}; letter-spacing: -0.04em; line-height: 1; }}
  .finds .t {{ font-size: 1rem; font-weight: 800; color: {INK}; margin: 10px 0 6px 0; }}
  .finds .b {{ font-size: .86rem; color: #5b6478; line-height: 1.55; }}
  .finds .b b {{ color: {INK}; font-weight: 700; }}
  .fhead {{ font-size: 1.08rem; font-weight: 800; color: {INK}; margin: 1.6rem 0 0 2px; }}

  [data-testid="stSidebar"] hr {{ display: none; }}
  [data-testid="stExpander"] {{ background: #fff; border-radius: 14px; border: 1px solid {LINE}; }}
</style>
""",
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------- #
# Data
# --------------------------------------------------------------------------- #
@st.cache_data(show_spinner=False)
def load(name: str) -> pd.DataFrame:
    path = DATA / f"{name}.csv"
    if not path.exists():
        st.error(f"Missing data file: {path.name}. Re-run the export step in the README.")
        st.stop()
    return pd.read_csv(path)


# --------------------------------------------------------------------------- #
# UI helpers
# --------------------------------------------------------------------------- #
ICON_PATHS = {
    "funded": "<path d='M12 3v18M16.5 7.5C15.5 6.5 14 6 12 6c-2.4 0-4 1.1-4 2.8 0 4 8.5 1.8 8.5 6 0 1.8-1.8 3.2-4.5 3.2-2 0-3.7-.7-4.7-1.9'/>",
    "loss": "<path d='M3 7l6 6 4-4 8 8M21 11v6h-6'/>",
    "recover": "<path d='M3 17l6-6 4 4 8-8M21 13V7h-6'/>",
    "scope": "<rect x='3' y='4' width='18' height='16' rx='3'/><path d='M3 10h18M8 15h3'/>",
}


def _ico(kind: str, color: str, bg: str) -> str:
    svg = (f"<svg width='20' height='20' viewBox='0 0 24 24' fill='none' stroke='{color}' stroke-width='2' "
           f"stroke-linecap='round' stroke-linejoin='round'>{ICON_PATHS[kind]}</svg>")
    return f"<div class='ico' style='background:{bg}'>{svg}</div>"


ICON_STYLE = {"blue": ("#257de0", "#E7F0FD"), "orange": ("#E9660F", "#FEEBDD"), "navy": (NAVY, "#E8EAF6")}


def page_header(eyebrow: str, title: str, subtitle: str, chips: list[str] | None = None) -> None:
    chip_html = "".join(f"<span class='chip'>{c}</span>" for c in (chips or []))
    st.markdown(
        f"<div class='ph'><div><div class='eyebrow'>{eyebrow}</div><h1>{title}</h1><p>{subtitle}</p></div>"
        f"<div class='chips'>{chip_html}</div></div>",
        unsafe_allow_html=True,
    )


_PANEL_N = [0]


def panel() -> "st.delta_generator.DeltaGenerator":
    _PANEL_N[0] += 1
    return st.container(border=True, key=f"panel_{_PANEL_N[0]}")


def ptitle(title: str, note: str | None = None) -> None:
    st.markdown(f"<div class='ptitle'>{title}</div>" + (f"<div class='pnote'>{note}</div>" if note else ""),
                unsafe_allow_html=True)


def section(title: str, note: str | None = None) -> None:  # kept for compatibility
    ptitle(title, note)


def kpi_strip(items: list[tuple]) -> None:
    """items: (icon_kind, accent, value, label, sub)"""
    cells = []
    for kind, accent, value, label, sub in items:
        color, bg = ICON_STYLE[accent]
        dot = {"blue": "#257de0", "orange": "#f47230", "navy": NAVY}[accent]
        cells.append(
            f"<div class='cell'><div class='top'><div class='value'>{value}</div>{_ico(kind, color, bg)}</div>"
            f"<div class='label'>{label}</div><div class='sub'><span class='dot' style='background:{dot}'></span>{sub}</div></div>")
    st.markdown(f"<div class='strip'>{''.join(cells)}</div>", unsafe_allow_html=True)


def ticker(items: list[tuple[str, str]]) -> None:
    parts = []
    for big, txt in items:
        parts.append(f"<div class='t'><div class='big'>{big}</div><div class='txt'>{txt}</div></div>")
    sep = "<div class='sep'></div>"
    st.markdown(f"<div class='ticker'>{sep.join(parts)}</div>", unsafe_allow_html=True)


def findings(items: list[tuple[str, str]]) -> None:
    cells = "".join(f"<div class='f'><div class='num'>{i + 1:02d}</div><div class='t'>{t}</div><div class='b'>{b}</div></div>"
                    for i, (t, b) in enumerate(items))
    st.markdown(f"<div class='fhead'>Key findings</div><div class='finds'>{cells}</div>", unsafe_allow_html=True)


def usd_m(x: float, decimals: int = 0) -> str:
    """Format a $-million value; switch to $B at >= 1000."""
    if abs(x) >= 1000:
        return f"${x / 1000:,.2f}B"
    return f"${x:,.{decimals}f}M"


def show(fig: go.Figure) -> None:
    cfg = {"displayModeBar": False}
    try:
        st.plotly_chart(fig, width="stretch", config=cfg)
    except TypeError:  # older Streamlit
        st.plotly_chart(fig, use_container_width=True, config=cfg)


def show_table(df: pd.DataFrame, **kwargs) -> None:
    try:
        st.dataframe(df, hide_index=True, width="stretch", **kwargs)
    except TypeError:
        st.dataframe(df, hide_index=True, use_container_width=True, **kwargs)


def style(fig: go.Figure, height: int = 330, legend: bool = False, pct: bool = False, cat: bool = False) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=4, r=8, t=18, b=6),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=INK_2, size=12),
        showlegend=legend,
        legend=dict(orientation="h", y=1.12, x=0, title=None, font=dict(color=INK)),
        hoverlabel=dict(bgcolor="white", bordercolor=GRID, font=dict(family=FONT, color=INK, size=12)),
        bargap=0.38,
        uniformtext=dict(minsize=12, mode="show"),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickcolor=GRID, ticks="outside", ticklen=4)
    fig.update_yaxes(gridcolor=GRID, gridwidth=1, zeroline=False, linecolor="rgba(0,0,0,0)",
                     ticksuffix="%" if pct else "")
    if cat:  # stop Plotly reading labels like "00-10" as dates
        fig.update_xaxes(type="category")
    try:  # rounded data ends (Plotly >= 5.x with cornerradius support)
        fig.update_traces(marker_cornerradius=4, selector=dict(type="bar"))
    except Exception:
        pass
    return fig


def bar(x, y, color, hover, labels=None, horizontal=False, name="") -> go.Bar:
    kwargs = dict(
        marker=dict(color=color),
        hovertemplate=hover + "<extra></extra>",
        name=name,
        cliponaxis=False,
    )
    if horizontal:
        kwargs.update(x=y, y=x, orientation="h")
    else:
        kwargs.update(x=x, y=y)
    if labels is not None:
        kwargs.update(text=labels, textposition="outside", textfont=dict(color=INK, size=12))
    return go.Bar(**kwargs)


# --------------------------------------------------------------------------- #
# Pages
# --------------------------------------------------------------------------- #
def page_overview() -> None:
    k = load("kpis").iloc[0]
    h = load("headlines").iloc[0]
    seg = load("segments")
    pri = load("priority").sort_values("loss_rank")
    grade = seg[seg.dimension == "grade"].set_index("segment").loc[GRADES].reset_index()

    page_header(
        "Overview",
        "Where does a lender lose money, and where can it win it back?",
        "Consumer loans issued 2012-2015 with a final outcome (fully paid or charged off), analysed in PostgreSQL.",
        ["2012-2015 vintages", f"{int(k.loans):,} loans", "Source: Lending Club"],
    )
    kpi_strip([
        ("funded", "navy", usd_m(k.funded_musd), "Funded", "loans issued, 2012-2015 vintages"),
        ("loss", "blue", f"{k.chargeoff_rate_pct:.1f}%", "Charge-off rate",
         f"{int(k.charged_off_loans):,} of {int(k.loans):,} loans"),
        ("recover", "orange", f"{k.net_recovery_rate_pct:.1f}%", "Net recovery rate", "of charged-off balance, net of fees"),
        ("loss", "blue", usd_m(k.net_loss_musd), "Net loss", f"on {usd_m(k.chargeoff_balance_musd)} charged off"),
    ])
    ticker([
        (usd_m(h.value_of_1pt_recovery_musd, 1), "is what every +1 percentage point of recovery is worth on this portfolio"),
        (usd_m(h.state_gap_uplift_musd, 1), "is the prize for lifting lagging states to the 75th-percentile state"),
    ])

    with panel():
        ptitle("Risk rises sharply with grade. Recovery does not move.",
               "Same loans, three views. Collections performs about the same on a grade A borrower as on a grade G one.")
        a_, b_, c_ = st.columns(3, gap="medium")
        with a_:
            st.caption("Charge-off rate by grade")
            f = go.Figure(bar(grade.segment, grade.chargeoff_rate_pct, BLUE,
                              "Grade %{x}<br>Charge-off rate %{y:.1f}%<br>Loans %{customdata:,}",
                              labels=[f"{v:.0f}%" if g in ("A", "G") else "" for g, v in zip(grade.segment, grade.chargeoff_rate_pct)]))
            f.update_traces(customdata=grade.loans)
            show(style(f, 290, pct=True, cat=True))
        with b_:
            st.caption("Net loss by grade ($M)")
            top_loss = set(grade.nlargest(2, "net_loss_musd").segment)
            f = go.Figure(bar(grade.segment, grade.net_loss_musd, BLUE,
                              "Grade %{x}<br>Net loss $%{y:,.0f}M",
                              labels=[f"${v:,.0f}M" if g in top_loss else "" for g, v in zip(grade.segment, grade.net_loss_musd)]))
            show(style(f, 290, cat=True))
        with c_:
            st.caption("Net recovery rate by grade")
            f = go.Figure(bar(grade.segment, grade.net_recovery_rate_pct, ORANGE,
                              "Grade %{x}<br>Net recovery rate %{y:.1f}%",
                              labels=[f"{v:.1f}%" if g in ("A", "G") else "" for g, v in zip(grade.segment, grade.net_recovery_rate_pct)]))
            f.update_yaxes(range=[0, 20])
            show(style(f, 290, pct=True, cat=True))

    top2 = pri.head(2)
    loan_share = top2.loans.sum() / k.loans * 100
    loss_share = top2.share_of_net_loss_pct.sum()
    names = " and ".join(f"{r.grade}-grade, {int(r.term_months)}-month, FICO {r.fico_band}" for r in top2.itertuples())
    term = seg[seg.dimension == "term"].set_index("segment")
    t60 = term.loc["60 months"]
    t60_loan_share = t60.loans / seg[seg.dimension == "term"].loans.sum() * 100
    t60_loss_share = t60.net_loss_musd / seg[seg.dimension == "term"].net_loss_musd.sum() * 100
    findings([
        ("Loss is concentrated",
         f"Two segments ({names}) are <b>{loan_share:.0f}% of loans</b> but <b>{loss_share:.0f}% of net loss</b>."),
        ("Recovery is undifferentiated",
         f"Net recovery sits between <b>{grade.net_recovery_rate_pct.min():.1f}% and {grade.net_recovery_rate_pct.max():.1f}%</b> "
         f"for every grade, while charge-off rates climb from {grade.chargeoff_rate_pct.iloc[0]:.1f}% to "
         f"{grade.chargeoff_rate_pct.iloc[-1]:.1f}%. One strategy for all leaves money on the table."),
        ("Long loans drive the losses",
         f"60-month loans are <b>{t60_loan_share:.0f}% of loans</b> but <b>{t60_loss_share:.0f}% of net loss</b>, "
         f"with a {t60.chargeoff_rate_pct:.1f}% charge-off rate."),
    ])


def page_vintage() -> None:
    v = load("vintage")
    fun = load("funnel")
    page_header("Vintage and delinquency", "How each year's loans performed",
                "And where today's active loans sit. Later vintages are still running, so they cannot be judged yet.",
                ["Issue years 2007-2020", "Snapshot data"])
    p1 = panel()
    with p1:
        ptitle("Charge-off and recovery rates by issue year",
               "Rates for 2017 onward are incomplete because most of those loans are still running. "
               "That is why the analysis scope is 2012-2015.")
    f = go.Figure()
    f.add_vrect(x0=2011.5, x1=2015.5, fillcolor=SCOPE_FILL, opacity=0.35, line_width=0, layer="below",
                annotation_text="Analysis scope", annotation_position="top left",
                annotation_font=dict(color=INK_2, size=11))
    f.add_vrect(x0=2016.5, x1=2020.5, fillcolor="#9aa3ad", opacity=0.12, line_width=0, layer="below",
                annotation_text="Still maturing", annotation_position="top left",
                annotation_font=dict(color=INK_2, size=11))
    f.add_trace(go.Scatter(x=v.issue_year, y=v.chargeoff_rate_resolved_pct, name="Charge-off rate", mode="lines+markers",
                           line=dict(color=BLUE, width=2.5), marker=dict(size=8, color=BLUE, line=dict(color="white", width=2)),
                           hovertemplate="%{x}<br>Charge-off rate %{y:.1f}%<extra></extra>"))
    f.add_trace(go.Scatter(x=v.issue_year, y=v.net_recovery_rate_pct, name="Net recovery rate", mode="lines+markers",
                           line=dict(color=ORANGE, width=2.5), marker=dict(size=8, color=ORANGE, line=dict(color="white", width=2)),
                           hovertemplate="%{x}<br>Net recovery rate %{y:.1f}%<extra></extra>"))
    last = v[v.issue_year == 2015].iloc[0]
    f.add_annotation(x=2015, y=last.chargeoff_rate_resolved_pct, text="Charge-off rate", showarrow=False,
                     yshift=16, font=dict(color=INK, size=12))
    f.add_annotation(x=2015, y=last.net_recovery_rate_pct, text="Net recovery rate", showarrow=False,
                     yshift=-18, font=dict(color=INK, size=12))
    f.update_xaxes(dtick=1)
    f.update_yaxes(rangemode="tozero")
    f.update_layout(hovermode="x unified")
    with p1:
        show(style(f, 360, legend=True, pct=True))

    left, right = st.columns(2, gap="medium")
    with left, panel():
        ptitle("Share of loans still active", "Why the later vintages cannot be judged yet.")
        colors = [BLUE if 2012 <= y <= 2015 else MUTED for y in v.issue_year]
        fb = go.Figure(bar(v.issue_year, v.still_active_pct, colors,
                           "%{x}<br>%{y:.1f}% still active",
                           labels=[f"{s:.0f}%" if y in (2015, 2018, 2019) else "" for y, s in zip(v.issue_year, v.still_active_pct)]))
        fb = style(fb, 320, pct=True)
        fb.update_xaxes(tickmode="array", tickvals=list(v.issue_year),
                        ticktext=[f"'{str(y)[2:]}" for y in v.issue_year], tickangle=0)
        show(fb)
    with right, panel():
        ptitle("Active portfolio by delinquency status",
               "Outstanding principal today, all vintages ($M). Snapshot only.")
        order = ["Current", "Grace Period", "Late 16-30", "Late 31-120", "Default"]
        act = fun.set_index("status_group").reindex(order).dropna().reset_index()
        ff = go.Figure(bar(act.status_group, act.outstanding_principal_musd, BLUE,
                           "%{y}<br>$%{x:,.0f}M outstanding<br>%{customdata:,} loans",
                           labels=[usd_m(s) for s in act.outstanding_principal_musd], horizontal=True))
        ff.update_traces(customdata=act.loans)
        ff.update_yaxes(autorange="reversed", showgrid=False)
        ff.update_xaxes(showgrid=True, gridcolor=GRID, showline=False, ticks="")
        ff = style(ff, 320)
        ff.update_xaxes(showgrid=True, gridcolor=GRID, showline=False, ticks="", tickprefix="$", ticksuffix="M",
                        tickformat=",.0f", range=[0, float(act.outstanding_principal_musd.max()) * 1.22])
        ff.update_layout(margin=dict(l=4, r=20, t=18, b=6))
        show(ff)
    st.markdown("<div class='fine'>This dataset is one snapshot per loan, not a month-by-month history, so a true "
                "roll rate (the share of dollars moving from one delinquency bucket to the next) cannot be computed. "
                "The status view above is the closest available proxy.</div>", unsafe_allow_html=True)


def _heat_text_color(value: float, lo: float, hi: float) -> str:
    return "white" if hi > lo and (value - lo) / (hi - lo) > 0.55 else INK


def page_segments() -> None:
    heat = load("heatmap")
    pri = load("priority").sort_values("loss_rank")
    seg = load("segments")
    page_header("Segment prioritiser", "Where to focus collections effort first",
                "Risk by grade and debt-to-income, the segments that carry the loss, and a free explorer.",
                ["826,616 loans", "Grade x term x FICO"])
    hp = panel()
    with hp:
        ptitle("Risk heatmap: grade by debt-to-income", "Pick a metric. Darker means a higher value.")
    metric = None
    with hp:
        metric = st.radio("Metric", ["Charge-off rate (%)", "Net loss ($M)", "Net recovery rate (%)"],
                          horizontal=True, label_visibility="collapsed")
    col = {"Charge-off rate (%)": "chargeoff_rate_pct", "Net loss ($M)": "net_loss_musd",
           "Net recovery rate (%)": "net_recovery_rate_pct"}[metric]
    unit_fmt = {"chargeoff_rate_pct": "{:.1f}%", "net_loss_musd": "${:,.0f}M", "net_recovery_rate_pct": "{:.1f}%"}[col]
    pivot = heat.pivot(index="grade", columns="dti_band", values=col).reindex(index=GRADES, columns=DTI_ORDER)
    lo, hi = float(pivot.min().min()), float(pivot.max().max())
    scale = BLUE_RAMP
    hf = go.Figure(go.Heatmap(
        z=pivot.values, x=DTI_ORDER, y=GRADES, colorscale=scale, xgap=3, ygap=3, showscale=False,
        hovertemplate="Grade %{y}, DTI %{x}<br>" + metric.split(" (")[0] + " %{z:,.1f}<extra></extra>",
    ))
    for gi, g in enumerate(GRADES):
        for di, d in enumerate(DTI_ORDER):
            val = pivot.iloc[gi, di]
            hf.add_annotation(x=d, y=g, text=unit_fmt.format(val), showarrow=False,
                              font=dict(color=_heat_text_color(val, lo, hi), size=12))
    hf.update_yaxes(autorange="reversed", showgrid=False, title=None)
    hf.update_xaxes(showgrid=False, side="bottom")
    hf = style(hf, 400, cat=True)
    hf.update_yaxes(type="category", autorange="reversed", showgrid=False)
    hf.update_layout(xaxis_title="Debt-to-income band", yaxis_title="Grade")
    with hp:
        show(hf)
        st.markdown("<div class='fine'>Grade and DTI explain charge-off risk; "
                    "net recovery barely varies across either.</div>", unsafe_allow_html=True)

    tp = panel()
    with tp:
        ptitle("Priority segments", "Grade x term x FICO band, ranked by net loss. Start at the top.")
        n = st.slider("Segments to show", 5, min(25, len(pri)), 10, key="topn_table")
    t = pri.head(n).copy()
    disp = pd.DataFrame({
        "Rank": t.loss_rank.astype(int),
        "Grade": t.grade,
        "Term": t.term_months.astype(int).astype(str) + " mo",
        "FICO": t.fico_band,
        "Loans": t.loans.astype(int),
        "Charge-off %": t.chargeoff_rate_pct,
        "Net recovery %": t.net_recovery_rate_pct,
        "Net loss $M": t.net_loss_musd,
        "Share of loss %": t.share_of_net_loss_pct,
        "Cumulative %": t.cumulative_share_pct,
    })
    with tp:
      show_table(disp, column_config={
        "Loans": st.column_config.NumberColumn(format="%d"),
        "Charge-off %": st.column_config.NumberColumn(format="%.1f"),
        "Net recovery %": st.column_config.NumberColumn(format="%.1f"),
        "Net loss $M": st.column_config.NumberColumn(format="%.1f"),
        "Share of loss %": st.column_config.NumberColumn(format="%.1f"),
        "Cumulative %": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f"),
    })
    with tp:
        st.markdown(
            f"<div class='fine'>The top {n} segments account for <b>{t.cumulative_share_pct.iloc[-1]:.0f}%</b> of net loss.</div>",
            unsafe_allow_html=True)

    xp = panel()
    with xp:
        ptitle("Segment explorer", "Pick a dimension to compare its segments.")
        dim = st.selectbox("Dimension", list(DIMENSIONS), format_func=DIMENSIONS.get, label_visibility="collapsed")
    s = seg[(seg.dimension == dim) & (seg.loans >= 1000)].copy()
    if dim in NATURAL_ORDER:
        s["segment"] = pd.Categorical(s.segment, NATURAL_ORDER[dim], ordered=True)
        s = s.sort_values("segment")
    else:
        s = s.sort_values("net_loss_musd", ascending=False).head(15)
    ex = go.Figure(bar(s.segment.astype(str), s.net_loss_musd, BLUE,
                       "%{x}<br>Net loss $%{y:,.0f}M<br>Charge-off rate %{customdata[0]:.1f}%"
                       "<br>Net recovery %{customdata[1]:.1f}%",
                       labels=[f"${v:,.0f}M" for v in s.net_loss_musd] if len(s) <= 8 else None))
    ex.update_traces(customdata=s[["chargeoff_rate_pct", "net_recovery_rate_pct"]].values)
    ex = style(ex, 340, cat=True)
    ex.update_yaxes(title="Net loss ($M)")
    with xp:
        show(ex)
        st.markdown("<div class='fine'>Segments with fewer than 1,000 loans are hidden to avoid noisy rates.</div>",
                    unsafe_allow_html=True)


def page_simulator() -> None:
    k = load("kpis").iloc[0]
    h = load("headlines").iloc[0]
    pri = load("priority").sort_values("loss_rank")
    states = load("states")
    page_header("Opportunity simulator", "What is a better collections strategy worth?",
                "Adjust the assumptions and see the dollars. A sizing exercise on historical loans, not a forecast.",
                ["Interactive", "2012-2015 vintages"])
    cp = panel()
    with cp:
        ptitle("Assumptions")
    ctl1, ctl2, ctl3 = cp.columns([1.2, 1, 1], gap="large")
    with ctl1:
        lift = st.slider("Recovery rate lift (percentage points)", 0.0, 10.0, 2.0, 0.5)
    with ctl2:
        scope = st.radio("Apply the lift to", ["Entire portfolio", "Top priority segments"], horizontal=False)
    with ctl3:
        n = st.slider("Number of top segments", 1, len(pri), 10, disabled=(scope == "Entire portfolio"))

    if scope == "Entire portfolio":
        balance = float(h.chargeoff_balance_musd)
        base_rate = float(k.net_recovery_rate_pct)
        scope_label = "entire portfolio"
    else:
        top = pri.head(n)
        balance = float(top.chargeoff_balance_musd.sum())
        base_rate = float((top.chargeoff_balance_musd * top.net_recovery_rate_pct).sum() / balance)
        scope_label = f"top {n} segments"
    uplift = lift / 100 * balance
    new_loss = float(k.net_loss_musd) - uplift
    reduction = uplift / float(k.net_loss_musd) * 100

    kpi_strip([
        ("recover", "orange", usd_m(uplift, 1), "Additional recoveries",
         f"+{lift:.1f} pts on the {scope_label} ({usd_m(balance)} charged off)"),
        ("loss", "blue", usd_m(new_loss, 0), "Net loss after", f"down {reduction:.1f}% from {usd_m(k.net_loss_musd, 0)}"),
        ("recover", "orange", f"{base_rate + lift:.1f}%", "Recovery rate on scope", f"up from {base_rate:.1f}%"),
    ])

    left, right = st.columns(2, gap="medium")
    with left, panel():
        ptitle("How the value scales with the lift", f"Additional recoveries on the {scope_label}.")
        xs = [i * 0.5 for i in range(0, 21)]
        ys = [x / 100 * balance for x in xs]
        lf = go.Figure()
        lf.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=ORANGE, width=2.5),
                                hovertemplate="+%{x:.1f} pts<br>$%{y:,.1f}M<extra></extra>", showlegend=False))
        lf.add_trace(go.Scatter(x=[lift], y=[uplift], mode="markers+text", text=[f"{usd_m(uplift, 1)}"],
                                textposition="top left", textfont=dict(color=INK, size=12),
                                marker=dict(size=12, color=ORANGE, line=dict(color="white", width=2)),
                                hovertemplate="+%{x:.1f} pts<br>$%{y:,.1f}M<extra></extra>", showlegend=False))
        lf = style(lf, 330)
        lf.update_xaxes(title="Recovery lift (percentage points)", ticksuffix=" pt")
        lf.update_yaxes(title="Additional recoveries ($M)")
        show(lf)
    with right, panel():
        ptitle("Compared with the state-gap opportunity", "Lifting lagging states to the 75th-percentile state.")
        entire = lift / 100 * float(h.chargeoff_balance_musd)
        topn = lift / 100 * float(pri.head(n).chargeoff_balance_musd.sum())
        names = ["Lift on entire portfolio", f"Lift on top {n} segments", "Close state gaps"]
        vals = [entire, topn, float(h.state_gap_uplift_musd)]
        cf = go.Figure(bar(names, vals, ORANGE, "%{x}<br>$%{y:,.1f}M",
                           labels=[usd_m(v, 1) for v in vals]))
        show(style(cf, 330, cat=True))

    sp = panel()
    with sp:
        ptitle("State recovery gaps",
               f"Additional recoveries if each state below the benchmark ({states.benchmark_p75_pct.iloc[0]:.1f}% net recovery) "
               "reached it. States with at least 1,000 charged-off loans.")
    s = states[states.uplift_to_benchmark_musd > 0].sort_values("uplift_to_benchmark_musd", ascending=False).head(12)
    sf = go.Figure(bar(s.state, s.uplift_to_benchmark_musd, ORANGE,
                       "%{y}<br>Uplift $%{x:,.2f}M<br>Current net recovery %{customdata:.1f}%",
                       labels=[f"${v:,.1f}M" for v in s.uplift_to_benchmark_musd], horizontal=True))
    sf.update_traces(customdata=s.net_recovery_rate_pct)
    sf.update_yaxes(autorange="reversed", showgrid=False)
    sf.update_xaxes(showgrid=True, gridcolor=GRID, ticks="")
    sf = style(sf, 380)
    sf.update_xaxes(showgrid=True, gridcolor=GRID, ticks="", tickprefix="$", ticksuffix="M", range=[0, float(s.uplift_to_benchmark_musd.max()) * 1.2])
    sf.update_yaxes(type="category", autorange="reversed", showgrid=False)
    sf.update_layout(margin=dict(l=4, r=20, t=18, b=6))
    with sp:
        show(sf)

    with st.expander("Assumptions"):
        st.markdown(
            "- A lift of *x* percentage points means net recoveries rise by *x*% of the charged-off balance in scope.\n"
            "- Net recovery = recoveries minus collection fees. The balance is funded amount minus principal repaid.\n"
            "- This is a sizing exercise on historical 2012-2015 loans, not a forecast. Real lift depends on "
            "treatment design, channel mix, compliance limits and borrower response, and should be proven in a controlled test.\n"
            "- State differences may partly reflect loan mix, loan size or local law; they are associations, not proven causes."
        )


def page_method() -> None:
    page_header("Methodology", "How the numbers were built",
                "And what they do not show. Read this before quoting any figure.", ["PostgreSQL 16", "raw > clean > analytics"])
    st.markdown(
        f"""
**Data.** Lending Club consumer loans, 2007 to 2020 Q3 (about 2.9 million records), loaded into PostgreSQL.
Layers: `raw` (all 142 columns as text), `clean` (typed, standardised, derived fields), `analytics` (views feeding this dashboard).

**Cleaning.** Percent signs and spaces stripped from rates; terms and dates parsed; a spurious index column and one
blank-status row removed; "does not meet the credit policy" statuses folded into fully paid or charged off.

**Scope.** Loans issued 2012-2015 with a final outcome (fully paid or charged off), 826,616 loans.
Later vintages are mostly still running, so their charge-off and recovery rates are incomplete.

**Definitions.**
- *Charge-off rate* = charged-off loans / (fully paid + charged-off loans).
- *Charged-off balance* = funded amount minus principal repaid (an approximation of principal lost at charge-off).
- *Net recovery* = post-charge-off recoveries minus collection fees. *Net recovery rate* = net recovery / charged-off balance.
- *Net loss* = charged-off balance minus net recovery. Interest income lost is not counted.

**Limits.**
- One snapshot per loan, not monthly history, so true roll rates and time-to-recovery curves cannot be computed.
- No contact data (calls, messages, promises to pay), so channel and timing strategy cannot be evaluated here.
- 2015 five-year loans were partly still active in 2020, which slightly overstates that vintage's charge-off rate.
- Segment and state differences are associations. They are not proof of cause.

**Reproduce.** SQL files live in `sql/`; run them in order, export the `analytics` views to `dashboard/data/`, then
`streamlit run dashboard/app.py`. Code: [{REPO_URL.replace('https://', '')}]({REPO_URL}).
"""
    )


# --------------------------------------------------------------------------- #
# Navigation
# --------------------------------------------------------------------------- #
PAGES = {
    "Overview": page_overview,
    "Vintage & delinquency": page_vintage,
    "Segment prioritiser": page_segments,
    "Opportunity simulator": page_simulator,
    "Methodology": page_method,
}

LOGO = ("<svg width='30' height='30' viewBox='0 0 24 24' fill='none'><rect x='3' y='13' width='4' height='8' rx='1.4' fill='white'/>"
        "<rect x='10' y='8' width='4' height='13' rx='1.4' fill='white'/><rect x='17' y='3' width='4' height='18' rx='1.4' fill='white'/></svg>")

with st.sidebar:
    st.markdown(
        f"<div class='brandbox'><div class='logo'>{LOGO}</div>"
        f"<div><div class='wordmark'>Recover<span>IQ</span></div><div class='wm-sub'>Collections analytics</div></div></div>"
        "<div class='navlabel'>Dashboard</div>",
        unsafe_allow_html=True,
    )
    choice = st.radio("Navigate", list(PAGES), label_visibility="collapsed")
    st.markdown(
        f"<div class='side-foot'><div class='rule'></div>"
        f"<a href='{REPO_URL}' target='_blank'>&#9679;&nbsp; Source on GitHub</a>"
        f"<div class='author'><div class='avatar'>RY</div><div><div class='n'>Rahul Kumar Yadav</div>"
        f"<div class='r'>PostgreSQL &middot; Python &middot; Streamlit</div></div></div></div>",
        unsafe_allow_html=True,
    )

_PANEL_N[0] = 0
PAGES[choice]()
