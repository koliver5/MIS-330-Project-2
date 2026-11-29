"""Visualize the five SQL query results with seaborn (static PNG) and Plotly (interactive HTML)."""

import sqlite3
from contextlib import closing

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go
import seaborn as sns
from matplotlib.ticker import FuncFormatter

from data_analysis import QUERIES
from data_loading import DATABASE_PATH, PROJECT_DIR

OUTPUT_DIR = PROJECT_DIR / "visualizations"

# One series per chart, so one hue; text and grid stay neutral.
BAR = "#257de0"
TEXT = "#191919"
MUTED = "#666666"
GRID = "#e5e5e5"
FONT = "Segoe UI, Helvetica, Arial, sans-serif"

# Extra query for question 4: per-cart values, so the chart can show spread, not just the mean.
CART_VALUES_SQL = """
    SELECT c.cart_id, COALESCE(u.gender, 'Unspecified') AS gender,
           COALESCE(SUM(i.discounted_total), 0) AS discounted_value
    FROM carts AS c
    JOIN users AS u USING (user_id)
    LEFT JOIN cart_items AS i USING (cart_id)
    GROUP BY c.cart_id, u.gender
"""


def money(value, _=None):
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:.3g}M"
    if abs(value) >= 1_000:
        return f"${value / 1_000:.0f}K"
    return f"${value:,.0f}"


def run_queries():
    with closing(sqlite3.connect(f"{DATABASE_PATH.as_uri()}?mode=ro", uri=True)) as connection:
        results = [(q, pd.read_sql_query(sql, connection)) for q, sql in QUERIES.items()]
        cart_values = pd.read_sql_query(CART_VALUES_SQL, connection)
    return results, cart_values


# ---------- seaborn (static) ----------

def style_seaborn():
    sns.set_theme(
        style="whitegrid",
        rc={
            "axes.edgecolor": GRID,
            "grid.color": GRID,
            "axes.labelcolor": MUTED,
            "xtick.color": MUTED,
            "ytick.color": TEXT,
            "text.color": TEXT,
            "axes.titleweight": "bold",
            "axes.titlesize": 13,
            "axes.titlelocation": "left",
            "font.size": 10,
        },
    )


def seaborn_hbar(df, x, y, title, xlabel, filename, fmt=None, note=None):
    fig, ax = plt.subplots(figsize=(9, 5.2))
    sns.barplot(data=df, x=x, y=y, color=BAR, ax=ax, width=0.7, edgecolor="white", linewidth=2)
    ax.set(title=title, xlabel=xlabel, ylabel="")
    ax.grid(axis="y", visible=False)
    sns.despine(left=True, bottom=True)
    fmt = fmt or (lambda v: f"{v:,.0f}")
    ax.bar_label(ax.containers[0], labels=[fmt(v) for v in df[x]], padding=4, color=MUTED, fontsize=9)
    ax.margins(x=0.12)
    if fmt is money:
        ax.xaxis.set_major_formatter(FuncFormatter(money))
    if note:
        fig.text(0.01, 0.01, note, color=MUTED, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.03 if note else 0, 1, 1))
    fig.savefig(OUTPUT_DIR / filename, dpi=150)
    plt.close(fig)


def seaborn_gender(cart_values, summary, filename):
    fig, ax = plt.subplots(figsize=(9, 4.6))
    order = summary["gender"].tolist()
    sns.boxplot(data=cart_values, x="discounted_value", y="gender", order=order, color="#cfe2f8",
                linecolor=BAR, width=0.5, fliersize=0, ax=ax, log_scale=True)
    sns.stripplot(data=cart_values, x="discounted_value", y="gender", order=order, color=BAR,
                  size=4, alpha=0.6, jitter=0.18, ax=ax)
    for i, row in summary.iterrows():
        ax.scatter(row["average_discounted_cart_value"], i, marker="D", s=70, color=TEXT, zorder=5,
                   label="Mean" if i == 0 else None)
        ax.annotate(f"mean {money(row['average_discounted_cart_value'])}  (n={row['carts']})",
                    (row["average_discounted_cart_value"], i), xytext=(0, -22),
                    textcoords="offset points", ha="center", color=TEXT, fontsize=9,
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.85))
    ax.xaxis.set_major_formatter(FuncFormatter(money))
    ax.set(title="Average discounted cart value by user gender",
           xlabel="Discounted cart value (log scale)", ylabel="")
    ax.legend(frameon=False, loc="upper left")
    sns.despine(left=True, bottom=True)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / filename, dpi=150)
    plt.close(fig)


# ---------- plotly (interactive) ----------

def plotly_layout(fig, title, xtitle, height=460, **xaxis):
    fig.update_layout(
        title=dict(text=title, x=0, xanchor="left", font=dict(size=17, color=TEXT)),
        font=dict(family=FONT, color=TEXT, size=12),
        plot_bgcolor="white", paper_bgcolor="white",
        height=height, margin=dict(l=10, r=40, t=60, b=50),
        hoverlabel=dict(bgcolor="white", bordercolor=GRID, font=dict(color=TEXT)),
        showlegend=False, bargap=0.3,
    )
    fig.update_xaxes(title=xtitle, gridcolor=GRID, zeroline=False, color=MUTED, **xaxis)
    fig.update_yaxes(autorange="reversed", color=TEXT, showgrid=False)
    return fig


def plotly_hbar(df, x, y, title, xtitle, hover, text=None, **xaxis):
    fig = go.Figure(go.Bar(
        x=df[x], y=df[y], orientation="h", marker=dict(color=BAR, line=dict(color="white", width=2)),
        text=text if text is not None else df[x], textposition="outside",
        textfont=dict(color=MUTED), cliponaxis=False,
        customdata=df, hovertemplate=hover + "<extra></extra>",
    ))
    return plotly_layout(fig, title, xtitle, **xaxis)


def plotly_gender(cart_values, summary):
    fig = go.Figure()
    for gender in summary["gender"]:
        values = cart_values.loc[cart_values["gender"] == gender, "discounted_value"]
        fig.add_trace(go.Box(
            x=values, name=gender, orientation="h", boxpoints="all", jitter=0.4, pointpos=0,
            marker=dict(color=BAR, size=6, opacity=0.6), line=dict(color=BAR),
            fillcolor="rgba(37,125,224,0.15)", customdata=cart_values.loc[values.index, "cart_id"],
            hovertemplate="Cart %{customdata}<br>%{x:$,.2f}<extra>" + gender + "</extra>",
        ))
    fig.add_trace(go.Scatter(
        x=summary["average_discounted_cart_value"], y=summary["gender"], mode="markers+text",
        marker=dict(symbol="diamond", size=13, color=TEXT, line=dict(color="white", width=2)),
        text=[f"mean {money(v)}" for v in summary["average_discounted_cart_value"]],
        textposition="top center", customdata=summary[["carts"]],
        hovertemplate="%{y}<br>Mean: %{x:$,.2f}<br>Carts: %{customdata[0]}<extra></extra>",
    ))
    return plotly_layout(fig, "Average discounted cart value by user gender",
                         "Discounted cart value (log scale)", type="log", tickprefix="$")


def build_html(figures, findings):
    sections = []
    for i, (fig, finding) in enumerate(zip(figures, findings)):
        chart = fig.to_html(full_html=False, include_plotlyjs="cdn" if i == 0 else False,
                            config={"displaylogo": False})
        sections.append(f'<section>{chart}<p class="finding">{finding}</p></section>')
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>MIS 330 Project 2 - DummyJSON Cart Visualizations</title>
<style>
  body {{ font-family: {FONT}; color: {TEXT}; background: #f6f6f6; margin: 0; }}
  main {{ max-width: 980px; margin: 0 auto; padding: 32px 20px; }}
  h1 {{ font-size: 24px; margin: 0 0 4px; }}
  .sub {{ color: {MUTED}; margin: 0 0 24px; }}
  section {{ background: white; border-radius: 8px; padding: 16px 20px; margin-bottom: 20px;
             border: 1px solid {GRID}; }}
  .finding {{ color: {TEXT}; line-height: 1.5; margin: 4px 0 0; }}
</style></head>
<body><main>
<h1>DummyJSON Carts: What Shoppers Put in Their Carts</h1>
<p class="sub">208 carts, 788 line items, 194 products, 208 users. Hover any mark for details.</p>
{''.join(sections)}
</main></body></html>"""


FINDINGS = [
    "Groceries (354 units) and Kitchen-Accessories (351) lead by a wide margin, almost twice the "
    "third category, Mobile-Accessories (196). Low-price everyday items move the most units.",
    "Value tells a different story than volume. Vehicle carts hold $1.68M of discounted value, more "
    "than the next three categories combined (Motorcycle, Mens-Watches, Womens-Watches). Groceries and "
    "Kitchen-Accessories, the two volume leaders, do not make the value top ten at all.",
    "Cat Food is the most widely carted product (12 carts), followed by Apple Airpods (10). The top ten "
    "is spread across groceries, electronics, fashion and home goods, so no one category dominates reach.",
    "Male users' carts average $20.3K versus $12.9K for female users, but the distributions overlap "
    "heavily. Both groups have a few very high-value carts (vehicles, watches) that pull the mean well "
    "above the typical cart: the medians are only $2.0K (male) and $1.5K (female). The gap mostly reflects "
    "a handful of outlier carts, not everyday spending.",
    "Four products have only one unit in stock but 11-13 units sitting in carts, 11-13x their listed "
    "stock. These items are at risk of overselling and are the first candidates for restocking.",
]


def main():
    if not DATABASE_PATH.is_file():
        raise SystemExit("Database missing. Run data_loading.py first.")
    OUTPUT_DIR.mkdir(exist_ok=True)
    results, cart_values = run_queries()
    units, value, reach, gender, pressure = (df for _, df in results)

    style_seaborn()
    seaborn_hbar(units, "units_in_carts", "category", "Top 10 categories by units in carts",
                 "Units in carts", "q1_units_by_category.png")
    seaborn_hbar(value, "discounted_cart_value", "category",
                 "Top 10 categories by discounted cart value", "Discounted cart value",
                 "q2_value_by_category.png", fmt=money)
    seaborn_hbar(reach, "carts", "title", "Top 10 products by number of carts",
                 "Distinct carts containing the product", "q3_products_by_carts.png",
                 note="Ties broken by product ID.")
    seaborn_gender(cart_values, gender, "q4_cart_value_by_gender.png")
    pressure_labels = pressure.assign(label=pressure["title"] + "  (stock " + pressure["stock"].astype(str) + ")")
    seaborn_hbar(pressure_labels, "cart_units_per_stock_unit", "label",
                 "Top 10 products by cart units per unit of stock", "Units in carts / units in stock",
                 "q5_cart_units_per_stock.png", fmt=lambda v: f"{v:.1f}x")

    figures = [
        plotly_hbar(units, "units_in_carts", "category", "Top 10 categories by units in carts",
                    "Units in carts", "%{y}<br>%{x:,} units"),
        plotly_hbar(value, "discounted_cart_value", "category",
                    "Top 10 categories by discounted cart value", "Discounted cart value",
                    "%{y}<br>%{x:$,.2f}", text=[money(v) for v in value["discounted_cart_value"]],
                    tickprefix="$"),
        plotly_hbar(reach, "carts", "title", "Top 10 products by number of carts",
                    "Distinct carts containing the product",
                    "%{y} (ID %{customdata[0]})<br>%{x} carts"),
        plotly_gender(cart_values, gender),
        plotly_hbar(pressure, "cart_units_per_stock_unit", "title",
                    "Top 10 products by cart units per unit of stock", "Units in carts / units in stock",
                    "%{y}<br>%{customdata[3]} in carts / %{customdata[2]} in stock<br>%{x:.2f}x",
                    text=[f"{v:.1f}x" for v in pressure["cart_units_per_stock_unit"]]),
    ]
    (OUTPUT_DIR / "dashboard.html").write_text(build_html(figures, FINDINGS), encoding="utf-8")

    print(f"Saved 5 PNG charts and dashboard.html to {OUTPUT_DIR}")
    medians = cart_values.groupby("gender")["discounted_value"].median()
    print("Median cart value by gender:", medians.round(2).to_dict())


if __name__ == "__main__":
    main()
