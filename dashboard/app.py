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

st.markdown(
    f"""
<style>
  html, body, [class*="css"] {{ font-family: {FONT}; }}
  #MainMenu, footer {{ visibility: hidden; }}
  [data-testid="stToolbar"] {{ visibility: hidden; }}
  header[data-testid="stHeader"] {{ background: transparent; }}
  .block-container {{ padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1180px; }}
  [data-testid="stSidebar"] {{ border-right: 1px solid {GRID}; }}
  [data-testid="stSidebar"] .block-container {{ padding-top: 1.6rem; }}

  .brand {{ font-size: 1.35rem; font-weight: 750; color: {INK}; letter-spacing: -0.01em; }}
  .brand span {{ color: {BLUE}; }}
  .tagline {{ font-size: .82rem; color: {INK_2}; margin: 2px 0 18px 0; line-height: 1.35; }}

  .ph h1 {{ font-size: 1.85rem; font-weight: 750; letter-spacing: -0.02em; color: {INK};
           margin: 0 0 4px 0; padding: 0; }}
  .ph p  {{ font-size: .95rem; color: {INK_2}; margin: 0 0 1.4rem 0; }}

  .sec {{ font-size: 1.02rem; font-weight: 650; color: {INK}; margin: 1.7rem 0 2px 0; }}
  .sec-note {{ font-size: .84rem; color: {INK_2}; margin: 0 0 6px 0; }}

  .kpi {{ background: #fff; border: 1px solid {GRID}; border-radius: 14px; padding: 18px 20px 16px 20px;
         box-shadow: 0 1px 2px rgba(16,24,40,.04); min-height: 138px; }}
  .kpi .label {{ font-size: .72rem; letter-spacing: .06em; text-transform: uppercase; color: {INK_2}; font-weight: 600; }}
  .kpi .value {{ font-size: 2.05rem; font-weight: 750; color: {INK}; line-height: 1.15; margin-top: 6px; letter-spacing: -0.02em; }}
  .kpi .sub   {{ font-size: .8rem; color: {INK_2}; margin-top: 5px; line-height: 1.35; }}
  .kpi.hl {{ border-left: 4px solid {BLUE}; }}
  .kpi.hl-o {{ border-left: 4px solid {ORANGE}; }}

  .card {{ background: #fff; border: 1px solid {GRID}; border-radius: 14px; padding: 16px 18px;
          box-shadow: 0 1px 2px rgba(16,24,40,.04); min-height: 150px; }}
  .card .t {{ font-size: .86rem; font-weight: 650; color: {INK}; margin-bottom: 6px; }}
  .card .b {{ font-size: .86rem; color: {INK_2}; line-height: 1.5; }}
  .card .b b {{ color: {INK}; font-weight: 650; }}

  .callout {{ background: #fff; border: 1px solid {GRID}; border-left: 4px solid {ORANGE}; border-radius: 12px;
             padding: 14px 18px; font-size: .92rem; color: {INK}; margin-top: 14px; }}
  .callout b {{ font-weight: 700; }}
  .fine {{ font-size: .78rem; color: {INK_2}; margin-top: 6px; line-height: 1.45; }}
  [data-testid="stMetric"] {{ background: #fff; }}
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
def page_header(title: str, subtitle: str) -> None:
    st.markdown(f"<div class='ph'><h1>{title}</h1><p>{subtitle}</p></div>", unsafe_allow_html=True)


def section(title: str, note: str | None = None) -> None:
    st.markdown(f"<div class='sec'>{title}</div>", unsafe_allow_html=True)
    if note:
        st.markdown(f"<div class='sec-note'>{note}</div>", unsafe_allow_html=True)


def kpi(label: str, value: str, sub: str = "", accent: str = "") -> str:
    cls = {"blue": "hl", "orange": "hl-o"}.get(accent, "")
    return (f"<div class='kpi {cls}'><div class='label'>{label}</div>"
            f"<div class='value'>{value}</div><div class='sub'>{sub}</div></div>")


def card(title: str, body_html: str) -> str:
    return f"<div class='card'><div class='t'>{title}</div><div class='b'>{body_html}</div></div>"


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
        "Where does a lender lose money, and where can it win it back?",
        f"{int(k.loans):,} consumer loans issued 2012-2015 with a final outcome (fully paid or charged off). "
        "Source: Lending Club public loan data, analysed in PostgreSQL.",
    )

    c1, c2, c3, c4 = st.columns(4, gap="medium")
    c1.markdown(kpi("Funded", usd_m(k.funded_musd), "loans issued, 2012-2015 vintages"), unsafe_allow_html=True)
    c2.markdown(kpi("Charge-off rate", f"{k.chargeoff_rate_pct:.1f}%",
                    f"{int(k.charged_off_loans):,} of {int(k.loans):,} loans", "blue"), unsafe_allow_html=True)
    c3.markdown(kpi("Net recovery rate", f"{k.net_recovery_rate_pct:.1f}%",
                    "of charged-off balance, net of fees", "orange"), unsafe_allow_html=True)
    c4.markdown(kpi("Net loss", usd_m(k.net_loss_musd),
                    f"on {usd_m(k.chargeoff_balance_musd)} charged off", "blue"), unsafe_allow_html=True)

    st.markdown(
        f"<div class='callout'>Every <b>+1 percentage point</b> of recovery is worth about "
        f"<b>{usd_m(h.value_of_1pt_recovery_musd, 1)}</b> on this portfolio. "
        f"Closing the gap between lagging states and the 75th-percentile state is worth "
        f"<b>{usd_m(h.state_gap_uplift_musd, 1)}</b>.</div>",
        unsafe_allow_html=True,
    )

    section("Risk rises sharply with grade. Recovery does not move.",
            "Same loans, three views. Collections performs about the same on a grade A borrower as on a grade G one.")
    a, b, c = st.columns(3, gap="medium")
    with a:
        st.caption("Charge-off rate by grade")
        f = go.Figure(bar(grade.segment, grade.chargeoff_rate_pct, BLUE,
                          "Grade %{x}<br>Charge-off rate %{y:.1f}%<br>Loans %{customdata:,}",
                          labels=[f"{v:.0f}%" if g in ("A", "G") else "" for g, v in zip(grade.segment, grade.chargeoff_rate_pct)]))
        f.update_traces(customdata=grade.loans)
        show(style(f, 290, pct=True, cat=True))
    with b:
        st.caption("Net loss by grade ($M)")
        top_loss = set(grade.nlargest(2, "net_loss_musd").segment)
        f = go.Figure(bar(grade.segment, grade.net_loss_musd, BLUE,
                          "Grade %{x}<br>Net loss $%{y:,.0f}M",
                          labels=[f"${v:,.0f}M" if g in top_loss else "" for g, v in zip(grade.segment, grade.net_loss_musd)]))
        show(style(f, 290, cat=True))
    with c:
        st.caption("Net recovery rate by grade")
        f = go.Figure(bar(grade.segment, grade.net_recovery_rate_pct, ORANGE,
                          "Grade %{x}<br>Net recovery rate %{y:.1f}%",
                          labels=[f"{v:.1f}%" if g in ("A", "G") else "" for g, v in zip(grade.segment, grade.net_recovery_rate_pct)]))
        f.update_yaxes(range=[0, 20])
        show(style(f, 290, pct=True, cat=True))

    section("Key findings")
    top2 = pri.head(2)
    loan_share = top2.loans.sum() / k.loans * 100
    loss_share = top2.share_of_net_loss_pct.sum()
    names = " and ".join(f"{r.grade}-grade, {int(r.term_months)}-month, FICO {r.fico_band}" for r in top2.itertuples())
    term = seg[seg.dimension == "term"].set_index("segment")
    t60 = term.loc["60 months"]
    t60_loan_share = t60.loans / seg[seg.dimension == "term"].loans.sum() * 100
    t60_loss_share = t60.net_loss_musd / seg[seg.dimension == "term"].net_loss_musd.sum() * 100
    f1, f2, f3 = st.columns(3, gap="medium")
    f1.markdown(card("Loss is concentrated",
                     f"Two segments ({names}) are <b>{loan_share:.0f}% of loans</b> but "
                     f"<b>{loss_share:.0f}% of net loss</b>."), unsafe_allow_html=True)
    f2.markdown(card("Recovery is undifferentiated",
                     f"Net recovery sits between <b>{grade.net_recovery_rate_pct.min():.1f}% and "
                     f"{grade.net_recovery_rate_pct.max():.1f}%</b> for every grade, while charge-off rates climb from "
                     f"{grade.chargeoff_rate_pct.iloc[0]:.1f}% to {grade.chargeoff_rate_pct.iloc[-1]:.1f}%. "
                     "A one-size-fits-all strategy leaves money on the table."), unsafe_allow_html=True)
    f3.markdown(card("Long loans drive the losses",
                     f"60-month loans are <b>{t60_loan_share:.0f}% of loans</b> but "
                     f"<b>{t60_loss_share:.0f}% of net loss</b>, with a "
                     f"{t60.chargeoff_rate_pct:.1f}% charge-off rate."), unsafe_allow_html=True)


def page_vintage() -> None:
    v = load("vintage")
    fun = load("funnel")
    page_header("Vintage performance and delinquency",
                "How each year's loans performed, and where today's active loans sit.")

    section("Charge-off and recovery rates by issue year",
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
    show(style(f, 360, legend=True, pct=True))

    left, right = st.columns(2, gap="large")
    with left:
        section("Share of loans still active", "Why the later vintages cannot be judged yet.")
        colors = [BLUE if 2012 <= y <= 2015 else MUTED for y in v.issue_year]
        fb = go.Figure(bar(v.issue_year, v.still_active_pct, colors,
                           "%{x}<br>%{y:.1f}% still active",
                           labels=[f"{s:.0f}%" if y in (2015, 2018, 2019) else "" for y, s in zip(v.issue_year, v.still_active_pct)]))
        fb = style(fb, 320, pct=True)
        fb.update_xaxes(tickmode="array", tickvals=list(v.issue_year),
                        ticktext=[f"'{str(y)[2:]}" for y in v.issue_year], tickangle=0)
        show(fb)
    with right:
        section("Active portfolio by delinquency status",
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
    page_header("Segment prioritiser", "Where to focus collections effort first.")

    section("Risk heatmap: grade by debt-to-income")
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
    show(hf)
    st.markdown("<div class='fine'>Darker = higher value. Grade and DTI explain charge-off risk; "
                "net recovery barely varies across either.</div>", unsafe_allow_html=True)

    section("Priority segments", "Grade x term x FICO band, ranked by net loss. Start at the top.")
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
    show_table(disp, column_config={
        "Loans": st.column_config.NumberColumn(format="%d"),
        "Charge-off %": st.column_config.NumberColumn(format="%.1f"),
        "Net recovery %": st.column_config.NumberColumn(format="%.1f"),
        "Net loss $M": st.column_config.NumberColumn(format="%.1f"),
        "Share of loss %": st.column_config.NumberColumn(format="%.1f"),
        "Cumulative %": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f"),
    })
    st.markdown(
        f"<div class='fine'>The top {n} segments account for <b>{t.cumulative_share_pct.iloc[-1]:.0f}%</b> of net loss.</div>",
        unsafe_allow_html=True)

    section("Segment explorer", "Pick a dimension to compare its segments.")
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
    show(ex)
    st.markdown("<div class='fine'>Segments with fewer than 1,000 loans are hidden to avoid noisy rates.</div>",
                unsafe_allow_html=True)


def page_simulator() -> None:
    k = load("kpis").iloc[0]
    h = load("headlines").iloc[0]
    pri = load("priority").sort_values("loss_rank")
    states = load("states")
    page_header("Opportunity simulator",
                "What is a better collections strategy worth? Adjust the assumptions and see the dollars.")

    ctl1, ctl2, ctl3 = st.columns([1.2, 1, 1], gap="large")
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

    c1, c2, c3 = st.columns(3, gap="medium")
    c1.markdown(kpi("Additional recoveries", usd_m(uplift, 1),
                    f"from +{lift:.1f} pts on the {scope_label} ({usd_m(balance)} charged off)", "orange"),
                unsafe_allow_html=True)
    c2.markdown(kpi("Net loss after", usd_m(new_loss, 0),
                    f"down {reduction:.1f}% from {usd_m(k.net_loss_musd, 0)}", "blue"), unsafe_allow_html=True)
    c3.markdown(kpi("Recovery rate on scope", f"{base_rate + lift:.1f}%",
                    f"up from {base_rate:.1f}%", "orange"), unsafe_allow_html=True)

    left, right = st.columns(2, gap="large")
    with left:
        section("How the value scales with the lift", f"Additional recoveries on the {scope_label}.")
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
    with right:
        section("Compared with the state-gap opportunity",
                "Lifting lagging states to the 75th-percentile state.")
        entire = lift / 100 * float(h.chargeoff_balance_musd)
        topn = lift / 100 * float(pri.head(n).chargeoff_balance_musd.sum())
        names = ["Lift on entire portfolio", f"Lift on top {n} segments", "Close state gaps"]
        vals = [entire, topn, float(h.state_gap_uplift_musd)]
        cf = go.Figure(bar(names, vals, ORANGE, "%{x}<br>$%{y:,.1f}M",
                           labels=[usd_m(v, 1) for v in vals]))
        show(style(cf, 330, cat=True))

    section("State recovery gaps",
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
    page_header("Methodology and limits", "How the numbers were built, and what they do not show.")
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
    "Vintage and delinquency": page_vintage,
    "Segment prioritiser": page_segments,
    "Opportunity simulator": page_simulator,
    "Methodology": page_method,
}

with st.sidebar:
    st.markdown("<div class='brand'>Recover<span>IQ</span></div>"
                "<div class='tagline'>Collections portfolio intelligence for consumer lending</div>",
                unsafe_allow_html=True)
    choice = st.radio("Navigate", list(PAGES), label_visibility="collapsed")
    st.markdown("---")
    st.markdown(
        f"<div class='fine'>Built by Rahul Kumar Yadav<br>PostgreSQL · Python · Streamlit<br>"
        f"<a href='{REPO_URL}' target='_blank'>View source on GitHub</a></div>",
        unsafe_allow_html=True,
    )

PAGES[choice]()
