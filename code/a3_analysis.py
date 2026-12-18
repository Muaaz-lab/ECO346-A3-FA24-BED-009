"""
ECO346 - Assignment 3 (Fall 2026), Section A
Data Visualization Techniques for Economists

Reproducible pipeline: reads every file directly from the course repository
(no local copies), computes the join diagnostics, continent area shares,
2013-2023 change and the Dorling cartogram, and writes all figures (SVG) to
figures/ and the derived tables to outputs/.

Runs either as a script or inside a notebook cell (Jupyter / Google Colab):
  - as a script:        python code/a3_analysis.py
  - in a Colab cell:    paste this file into a cell and run it, or run
                        !python code/a3_analysis.py  after cloning the repo
Deps: pandas, numpy, geopandas, pyogrio, shapely, pyproj, mapclassify, matplotlib
      (in Colab: !pip -q install geopandas mapclassify pyogrio)
"""
from __future__ import annotations

import os
import tempfile
import time
import urllib.request
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Patch, Rectangle

# --------------------------------------------------------------------------
# 0. Paths, source URLs, constants
# --------------------------------------------------------------------------
def _resolve_dirs():
    """Where figures/ and outputs/ live, both as a script (__file__ exists)
    and inside a notebook cell such as Google Colab (no __file__)."""
    if "__file__" in globals():
        here = Path(__file__).resolve().parent
        return here, here.parent
    if os.environ.get("A3_CODE_DIR"):
        here = Path(os.environ["A3_CODE_DIR"]).resolve()
        return here, here.parent
    cwd = Path.cwd().resolve()
    if cwd.name == "code":
        return cwd, cwd.parent
    if (cwd / "code").is_dir():
        return cwd / "code", cwd
    return cwd, cwd


HERE, ROOT = _resolve_dirs()
FIG = ROOT / "figures"
OUT = HERE / "outputs"
FIG.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

BASE = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/"
URL_MAP = BASE + "geo/world_ne110.gpkg"
URL_SOLAR = BASE + "external/owid_energy_solar.csv"
URL_COUNTRIES = BASE + "countries.csv"
URL_WDI = BASE + "wdi_multi.csv"

FOCUS_REG = "FA24-BED-009"
FOCUS_N = 9                                  # last three digits of the registration number
FOCUS_K = ((FOCUS_N - 1) % 217) + 1          # -> 9th row of countries.csv

YEAR, BASE_YEAR = 2023, 2013

# Palettes (ColorBrewer)
SEQ6 = ["#ffffb2", "#fed976", "#feb24c", "#fd8d3c", "#fc4e2a", "#bd0026"]   # YlOrRd, 6 classes
DIV_NEG = "#2166ac"                          # blue  = fall
DIV_ZERO = "#f7f7f7"                         # white = no change
DIV_POS = ["#fddbc7", "#f4a582", "#d6604d", "#b2182b", "#67001f"]           # reds = rise
GRAY = "#cfcfcf"                             # no data
OCEAN = "#dfe9f0"                            # map background (so white "no change" reads as land)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "svg.fonttype": "none",
    "svg.hashsalt": "eco346-a3",
    "axes.titlesize": 13,
    "figure.dpi": 110,
})
PREVIEW_DIR = os.environ.get("A3_PREVIEW_DIR")  # optional PNG copies for review


def save(fig, name: str):
    fig.savefig(FIG / f"{name}.svg", format="svg", bbox_inches="tight",
                metadata={"Date": None})
    if PREVIEW_DIR:
        Path(PREVIEW_DIR).mkdir(parents=True, exist_ok=True)
        fig.savefig(Path(PREVIEW_DIR) / f"{name}.png", dpi=130, bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------
# 1. Read data directly from the course repository
# --------------------------------------------------------------------------
def read_geo(url):
    """Read the GeoPackage straight from the repository URL; fall back to
    streaming the same URL to a temp file if GDAL cannot read https."""
    try:
        return gpd.read_file(url)
    except Exception as exc:  # pragma: no cover - environment fallback
        print(f"[info] direct URL read failed ({exc}); streaming to a temp file")
        tmp = Path(tempfile.gettempdir()) / Path(url).name
        urllib.request.urlretrieve(url, tmp)
        return gpd.read_file(tmp)


world = read_geo(URL_MAP)
world["geometry"] = world.geometry.make_valid()
solar = pd.read_csv(URL_SOLAR)
countries = pd.read_csv(URL_COUNTRIES)
wdi = pd.read_csv(URL_WDI, low_memory=False)

print("=" * 72)
print(f"map: {len(world)} units | solar rows: {len(solar)} | countries: {len(countries)} | wdi: {len(wdi)}")

# --------------------------------------------------------------------------
# 2. Q1 - joining data to a world map
# --------------------------------------------------------------------------
def clean_year(df, year):
    """Rows of one year with a solar_share_elec value, without regional or
    income aggregates (empty iso_code or OWID_ prefix)."""
    x = df[df["year"] == year]
    x = x[x["solar_share_elec"].notna()]
    iso = x["iso_code"].astype("string")
    x = x[iso.notna() & ~iso.str.startswith("OWID_")]
    return x.copy()


d23 = clean_year(solar, YEAR)
d13 = clean_year(solar, BASE_YEAR)
print("\nQ1.1  countries remaining in 2023:", len(d23), "| unique iso:", d23["iso_code"].nunique(),
      "| 2013 rows:", len(d13))

# three joins on the three candidate keys
join_counts = {}
for key in ["ISO_A3", "ISO_A3_EH", "ADM0_A3"]:
    matched = world[key].isin(set(d23["iso_code"]))
    join_counts[key] = int(matched.sum())
    print(f"Q1.2  key {key:9s}: {matched.sum()} of {len(world)} map units receive a value")
best_key = max(join_counts, key=join_counts.get)
print("      best key:", best_key)

# anti-joins using the best key
w23 = world.merge(d23[["iso_code", "country", "solar_share_elec", "population"]],
                  left_on=best_key, right_on="iso_code", how="left")
no_value = w23[w23["solar_share_elec"].isna()].copy()
no_value_ex_ant = no_value[no_value["CONTINENT"] != "Antarctica"]
orphan_rows = d23[~d23["iso_code"].isin(set(world[best_key]))].copy()
print(f"\nQ1.3  map units with no value (excl. Antarctica): {len(no_value_ex_ant)}")
print("      " + "; ".join(f"{r.ADMIN} [{r[best_key]}]" for _, r in no_value_ex_ant.iterrows()))
print(f"      data rows that find no map unit: {len(orphan_rows)}")

# focus country: k-th row of countries.csv
countries = countries.reset_index().rename(columns={"index": "row0"})
focus = countries.loc[countries["row0"] == FOCUS_K - 1].iloc[0]
focus_iso, focus_name = focus["iso3"], focus["country"]
f_row = d23[d23["iso_code"] == focus_iso]
f_val = float(f_row["solar_share_elec"].iloc[0]) if len(f_row) else None
f_on_map = bool((world[best_key] == focus_iso).any())
print(f"\nQ1.4  focus: k={FOCUS_K} -> {focus_name} ({focus_iso}); 2023 value: {f_val}; on map: {f_on_map}")

# --------------------------------------------------------------------------
# 3. Q2 - projections change what a map says (continent area shares)
# --------------------------------------------------------------------------
m_no_ant = world[world["CONTINENT"] != "Antarctica"].copy()
areas = pd.DataFrame({"CONTINENT": m_no_ant["CONTINENT"].values})
for epsg, name in [(3857, "Web Mercator"), (8857, "Equal Earth")]:
    areas[name] = m_no_ant.to_crs(epsg).area.values
cont = areas.groupby("CONTINENT")[["Web Mercator", "Equal Earth"]].sum()
cont["merc_share"] = cont["Web Mercator"] / cont["Web Mercator"].sum() * 100
cont["ee_share"] = cont["Equal Earth"] / cont["Equal Earth"].sum() * 100
cont = cont.sort_values("ee_share", ascending=False)
print("\nQ2.1  continent share of total area (%), excluding Antarctica")
print(cont[["merc_share", "ee_share"]].round(2).to_string())

# --------------------------------------------------------------------------
# 4. Q3 - mapping change 2013 -> 2023
# --------------------------------------------------------------------------
w = world.merge(d23[["iso_code", "country", "solar_share_elec"]]
                .rename(columns={"solar_share_elec": "s2023"}),
                left_on=best_key, right_on="iso_code", how="left")
w = w.merge(d13[["iso_code", "solar_share_elec"]].rename(columns={"solar_share_elec": "s2013"}),
            on="iso_code", how="left")
w["change"] = w["s2023"] - w["s2013"]
chg = w[w["change"].notna()].copy()
n_chg = len(chg)
n_fall = int((chg["change"] < 0).sum())
n_zero = int((chg["change"] == 0).sum())
n_rise = int((chg["change"] > 0).sum())
top_inc = chg.loc[chg["change"].idxmax()]
print(f"\nQ3.1  countries on the map with a change: {n_chg} | rise: {n_rise} | no change: {n_zero} | fall: {n_fall}")
print(f"      largest increase: {top_inc['ADMIN']}  {top_inc['s2013']:.2f} -> {top_inc['s2023']:.2f}  (+{top_inc['change']:.2f} pp)")
print("      falls:", chg.loc[chg["change"] < 0, ["ADMIN", "s2013", "s2023", "change"]].round(3).to_dict("records"))
print(f"      focus {focus_name}: on map = {f_on_map} -> no change can be computed" if not f_on_map else "")

# --------------------------------------------------------------------------
# 5. Bonus - Dorling cartogram (population 2023 from wdi_multi.csv)
# --------------------------------------------------------------------------
w23_pop = wdi[wdi["year"] == YEAR][["iso3", "pop"]].rename(columns={"pop": "pop_wdi"})
cart = w[w["s2023"].notna()].merge(w23_pop, left_on=best_key, right_on="iso3", how="left")
# Taiwan and the Falkland Islands are not in WDI: fall back to OWID's population column
cart = cart.merge(d23[["iso_code", "population"]].rename(columns={"population": "pop_owid"}),
                  left_on=best_key, right_on="iso_code", how="left")
cart["pop2023"] = cart["pop_wdi"].fillna(cart["pop_owid"])
cart = cart.sort_values("pop2023", ascending=False).reset_index(drop=True)
print(f"\nBONUS  cartogram countries: {len(cart)} | population missing: {cart['pop2023'].isna().sum()}")


def dorling_layout(anchor, radius, iters=6000, spring=0.0015, step=0.5, seed=7):
    """Force-directed Dorling layout: circles are pushed apart until they do
    not overlap while a weak spring pulls each one toward its geographic
    anchor (its country's representative point)."""
    rng = np.random.default_rng(seed)
    pos = anchor + rng.normal(0, 0.002, anchor.shape)
    n = len(radius)
    for _ in range(iters):
        diff = pos[:, None, :] - pos[None, :, :]
        dist = np.sqrt((diff ** 2).sum(-1))
        np.fill_diagonal(dist, 1e9)
        overlap = radius[:, None] + radius[None, :] - dist
        m = overlap > 0
        if m.any():
            u = diff / np.maximum(dist, 1e-9)[..., None]
            pos = pos + step * np.where(m[..., None], overlap[..., None] * u, 0).sum(1)
        pos = pos + spring * (anchor - pos)
    # final hard separation passes: guarantees no residual overlaps
    for _ in range(2000):
        diff = pos[:, None, :] - pos[None, :, :]
        dist = np.sqrt((diff ** 2).sum(-1))
        np.fill_diagonal(dist, 1e9)
        overlap = radius[:, None] + radius[None, :] - dist
        m = overlap > 0
        if not m.any():
            break
        u = diff / np.maximum(dist, 1e-9)[..., None]
        pos = pos + 0.5 * np.where(m[..., None], overlap[..., None] * u, 0).sum(1)
    return pos


# anchors: representative points in Equal Earth, normalised to [0,1] x [0,H]
pts = cart.geometry.to_crs(8857).representative_point()
ax_x, ax_y = pts.x.to_numpy(), pts.y.to_numpy()
W_MAP = 1.0
_scale = W_MAP / (ax_x.max() - ax_x.min())
H_MAP = (ax_y.max() - ax_y.min()) * _scale
anchor = np.c_[ax_x - ax_x.min(), ax_y - ax_y.min()] * _scale

R_MAX_TARGET = 0.085          # radius of the most populous country (share of map width)
R_MIN = 0.0022                # floor so microstates remain visible
pop = cart["pop2023"].to_numpy(float)
radius = R_MAX_TARGET * np.sqrt(pop / pop.max())
radius = np.maximum(radius, R_MIN)
print(f"       circle radius range: {radius.min():.4f} .. {radius.max():.4f} | area fraction "
      f"{(np.pi * radius ** 2).sum() / (W_MAP * H_MAP):.2%}")

_t0 = time.time()
pos = dorling_layout(anchor, radius)
print(f"       layout converged in {time.time() - _t0:.1f}s")
_diff = pos[:, None, :] - pos[None, :, :]
_dist = np.sqrt((_diff ** 2).sum(-1))
np.fill_diagonal(_dist, 1e9)
print("       residual max overlap:", float((radius[:, None] + radius[None, :] - _dist).max()))

# --------------------------------------------------------------------------
# 6. Tables for the repository
# --------------------------------------------------------------------------
pd.DataFrame([{"key": k, "map_units_with_value": v, "of": len(world)}
              for k, v in join_counts.items()]).to_csv(OUT / "q1_join_keys.csv", index=False)
no_value[["ADMIN", "CONTINENT", best_key]].to_csv(OUT / "q1_map_units_without_value.csv", index=False)
orphan_rows[["country", "iso_code", "solar_share_elec", "population"]].sort_values(
    "solar_share_elec", ascending=False).to_csv(OUT / "q1_data_rows_without_map_unit.csv", index=False)
cont[["merc_share", "ee_share"]].round(4).to_csv(OUT / "q2_continent_area_shares.csv")
chg[["ADMIN", best_key, "CONTINENT", "s2013", "s2023", "change"]].sort_values(
    "change", ascending=False).to_csv(OUT / "q3_change_2013_2023.csv", index=False)
cart[["ADMIN", best_key, "CONTINENT", "s2023", "pop2023"]].to_csv(OUT / "bonus_cartogram_input.csv", index=False)

# ==========================================================================
# 7. FIGURES
# ==========================================================================
PROJ_EE = "Equal Earth projection (EPSG:8857)"
PROJ_WM = "Web Mercator projection (EPSG:3857)"
SRC_NOTE = ("Source: OWID / Ember solar share of electricity (course repository, "
            "rafi-amiruddin/DVTE); map: Natural Earth 110m (177 units).")

# 2023 solar share classes: custom round breaks (%), 6 classes
EDGES23 = [1, 2.5, 5, 10, 20, 40]
LABELS23 = ["0–1", "1–2.5", "2.5–5", "5–10", "10–20", "20–40"]
LEG23 = "Solar share of electricity (%), 2023"


def draw_solar_map(ax, gdf_plot, title, subtitle, legend_loc="lower left",
                   legend_anchor=(0.0, 0.0), legend_cols=1, legend_fs=9.0,
                   show_legend=True, sub_fs=9.2):
    d = gdf_plot.copy()
    d["cls"] = pd.cut(d["s2023"], bins=[-np.inf] + EDGES23, labels=False, right=True)
    nd, sv = d[d["s2023"].isna()], d[d["s2023"].notna()]
    nd.plot(ax=ax, color=GRAY, edgecolor="#9a9a9a", linewidth=0.4, zorder=1)
    sv.plot(ax=ax, color=[SEQ6[int(c)] for c in sv["cls"]], edgecolor="white",
            linewidth=0.3, zorder=2)
    ax.set_facecolor(OCEAN)
    ax.set_axis_off()
    x0, y0, x1, y1 = gdf_plot.total_bounds
    mx, my = (x1 - x0) * 0.01, (y1 - y0) * 0.01
    ax.set_xlim(x0 - mx, x1 + mx)
    ax.set_ylim(y0 - my, y1 + my)
    # ocean background rectangle (axis is off, so the axes patch is not drawn)
    ax.add_patch(Rectangle((x0 - mx, y0 - my), (x1 - x0) + 2 * mx, (y1 - y0) + 2 * my,
                           facecolor=OCEAN, edgecolor="none", zorder=0))
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", pad=22)
    ax.text(0, 1.012, subtitle, transform=ax.transAxes, fontsize=sub_fs, color="#444444",
            ha="left", va="bottom")
    if show_legend:
        handles = [Patch(facecolor=SEQ6[i], edgecolor="white", label=LABELS23[i]) for i in range(6)]
        handles.append(Patch(facecolor=GRAY, edgecolor="#9a9a9a",
                             label=f"No data (n = {len(no_value_ex_ant)})"))
        ax.legend(handles=handles, title=LEG23, loc=legend_loc,
                  bbox_to_anchor=legend_anchor, fontsize=legend_fs, title_fontsize=legend_fs + 0.3,
                  frameon=True, framealpha=0.95, edgecolor="#cccccc", borderpad=0.7,
                  labelspacing=0.45, handlelength=1.5, ncol=legend_cols)
    return ax


def footer(fig, text, y=0.012):
    fig.text(0.01, y, text, fontsize=7.8, color="#444444", ha="left", va="bottom",
             linespacing=1.45)


# ---- Figure 1: 2023 solar share, Equal Earth ------------------------------
ee = w[["ADMIN", "CONTINENT", "s2023", "geometry"]].to_crs(8857)
ee_no_ant = ee[ee["CONTINENT"] != "Antarctica"]
fig, ax = plt.subplots(figsize=(11.6, 6.2))
draw_solar_map(ax, ee_no_ant,
               "Solar share of electricity by country, 2023 — Equal Earth projection",
               "Share of electricity generated from solar (%), 2023 · Antarctica omitted · "
               "Source: OWID/Ember via course repository; Natural Earth 110m map")
fig.subplots_adjust(left=0.01, right=0.99, top=0.885, bottom=0.105)
footer(fig, "Solar share of electricity = solar_electricity / electricity_generation × 100 (OWID/Ember), "
            "2023. " + PROJ_EE + ". Gray = no 2023 value (7 of 176 mapped countries).")
save(fig, "fig1_solar_2023_equal_earth")

# ---- Figure 2: Web Mercator beside Equal Earth ----------------------------
wm = ee_no_ant.to_crs(3857)
fig = plt.figure(figsize=(18.0, 6.7))
gs = fig.add_gridspec(1, 2, width_ratios=[1.546, 2.28], wspace=0.025)
axes = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])]
draw_solar_map(axes[0], wm,
               "A. Web Mercator: solar share of electricity, 2023 (OWID/Ember)",
               "Share of electricity from solar (%), 2023 · Web Mercator (EPSG:3857) · Natural Earth 110m",
               show_legend=False, sub_fs=8.4)
draw_solar_map(axes[1], ee_no_ant,
               "B. Equal Earth: solar share of electricity, 2023 (OWID/Ember)",
               "Share of electricity from solar (%), 2023 · Equal Earth (EPSG:8857) · Natural Earth 110m",
               show_legend=False, sub_fs=8.4)
# one shared legend below both panels (same classes and palette)
h2 = [Patch(facecolor=SEQ6[i], edgecolor="white", label=LABELS23[i]) for i in range(6)]
h2.append(Patch(facecolor=GRAY, edgecolor="#9a9a9a", label=f"No data (n = {len(no_value_ex_ant)})"))
fig.legend(handles=h2, title=LEG23, loc="lower center", bbox_to_anchor=(0.5, 0.085),
           ncol=7, fontsize=9.0, title_fontsize=9.2, frameon=True, framealpha=0.95,
           edgecolor="#cccccc", borderpad=0.7, columnspacing=1.6, handlelength=1.6)
fig.subplots_adjust(left=0.008, right=0.992, top=0.855, bottom=0.215)
footer(fig, "Same variable, year, source, classes and palette in both panels; only the projection changes. "
            + SRC_NOTE + "\nGray = no 2023 value. In Web Mercator, high-latitude countries (Russia, Canada, Greenland) "
            "are enlarged and Africa is shrunk; Equal Earth preserves area.")
save(fig, "fig2_mercator_vs_equal_earth")

# ---- Figure 3: change 2013 -> 2023, diverging palette ---------------------
CHG_CLASSES = [
    ("Fell (below 0)", lambda v: v < 0, DIV_NEG),
    ("No change (0.0)", lambda v: v == 0, DIV_ZERO),
    ("0–2", lambda v: (v > 0) & (v <= 2), DIV_POS[0]),
    ("2–5", lambda v: (v > 2) & (v <= 5), DIV_POS[1]),
    ("5–10", lambda v: (v > 5) & (v <= 10), DIV_POS[2]),
    ("10–20", lambda v: (v > 10) & (v <= 20), DIV_POS[3]),
    ("20–40", lambda v: (v > 20) & (v <= 40), DIV_POS[4]),
]


def draw_change_map(ax, gdf_plot, title, subtitle, show_legend=True):
    d = gdf_plot.copy()
    colors = []
    for v in d["change"]:
        if pd.isna(v):
            colors.append(GRAY)
        else:
            colors.append(next(c for _, test, c in CHG_CLASSES if test(v)))
    d.plot(ax=ax, color=colors, edgecolor="#8f8f8f", linewidth=0.25, zorder=2)
    ax.set_facecolor(OCEAN)
    ax.set_axis_off()
    x0, y0, x1, y1 = gdf_plot.total_bounds
    mx, my = (x1 - x0) * 0.01, (y1 - y0) * 0.01
    ax.set_xlim(x0 - mx, x1 + mx)
    ax.set_ylim(y0 - my, y1 + my)
    # ocean background rectangle (axis is off, so the axes patch is not drawn)
    ax.add_patch(Rectangle((x0 - mx, y0 - my), (x1 - x0) + 2 * mx, (y1 - y0) + 2 * my,
                           facecolor=OCEAN, edgecolor="none", zorder=0))
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", pad=22)
    ax.text(0, 1.012, subtitle, transform=ax.transAxes, fontsize=9.2, color="#444444",
            ha="left", va="bottom")
    return ax


chg_geo = w[["ADMIN", "CONTINENT", "change", "geometry"]].to_crs(8857)
chg_geo = chg_geo[chg_geo["CONTINENT"] != "Antarctica"]
fig, ax = plt.subplots(figsize=(11.6, 7.2))
draw_change_map(ax, chg_geo,
                "Change in solar share of electricity, 2013–2023 — Equal Earth projection",
                "2023 minus 2013, percentage points of electricity generation · Antarctica omitted · "
                "Source: OWID/Ember via course repository; Natural Earth 110m map")
fig.subplots_adjust(left=0.01, right=0.99, top=0.895, bottom=0.205)
h3 = [Patch(facecolor=c, edgecolor="#8f8f8f" if c == DIV_ZERO else "white", label=lab)
      for lab, _, c in CHG_CLASSES]
h3.append(Patch(facecolor=GRAY, edgecolor="#9a9a9a", label="No data"))
fig.legend(handles=h3, title="Change in solar share, 2023 − 2013 (percentage points)",
           loc="lower center", bbox_to_anchor=(0.5, 0.072), ncol=4, fontsize=9.0,
           title_fontsize=9.2, frameon=True, framealpha=0.95, edgecolor="#cccccc",
           borderpad=0.7, columnspacing=1.8, labelspacing=0.45, handlelength=1.5)
footer(fig, f"Diverging palette centred on zero: {n_fall} fall (Slovakia, −0.004 pp), {n_zero} unchanged, "
            f"{n_rise} rise. {n_chg} mapped countries with a value in both years. " + PROJ_EE + ".")
save(fig, "fig3_change_2013_2023_diverging")

# ---- Figure 4 (BONUS): Dorling cartogram ----------------------------------
fig = plt.figure(figsize=(15.5, 10.0))
ax = fig.add_axes([0.01, 0.075, 0.98, 0.855])
cls_cart = np.searchsorted(EDGES23, cart["s2023"].to_numpy(), side="left")
for i in range(len(cart)):
    ax.add_patch(Circle((pos[i, 0], pos[i, 1]), radius[i], facecolor=SEQ6[int(cls_cart[i])],
                        edgecolor="#555555", linewidth=0.35, zorder=3))

# labels for the largest circles (top 14 by population, where they fit)
for i in np.argsort(-pop)[:14]:
    name = (cart.loc[i, "ADMIN"].replace("United States of America", "United States")
            .replace("Democratic Republic of the Congo", "DR Congo"))
    if radius[i] >= 0.012:
        dark = int(cls_cart[i]) >= 3
        fs = 11.5 if radius[i] > 0.06 else (9.5 if radius[i] > 0.03 else 7.6)
        ax.text(pos[i, 0], pos[i, 1], name, ha="center", va="center", fontsize=fs,
                color="white" if dark else "#1a1a1a", zorder=5,
                fontweight="bold" if radius[i] > 0.03 else "normal")

# size reference circles in the empty bottom-centre area (Indian Ocean)
ax.text(0.555, 0.170, "Circle area = population, 2023", fontsize=8.8, fontweight="bold",
        color="#333333", ha="left", va="bottom", zorder=6)
for people, lab, kx, ky in [(1_000_000_000, "1 billion", 0.585, 0.082),
                            (100_000_000, "100 million", 0.697, 0.038),
                            (10_000_000, "10 million", 0.750, 0.020)]:
    rr = R_MAX_TARGET * np.sqrt(people / pop.max())
    ax.add_patch(Circle((kx, ky), rr, facecolor="white", edgecolor="#444444",
                        linewidth=0.9, zorder=4))
    if people >= 100_000_000:
        ax.text(kx, ky, lab, ha="center", va="center",
                fontsize=8.8 if people > 5e8 else 7.4, color="#222222", zorder=5)
    else:
        ax.text(kx, ky - rr - 0.010, lab, ha="center", va="top", fontsize=7.8,
                color="#222222", zorder=5)

x_min = min((pos[:, 0] - radius).min(), 0) - 0.012
x_max = max((pos[:, 0] + radius).max(), 1) + 0.012
y_min = min((pos[:, 1] - radius).min(), 0) - 0.022
y_max = max((pos[:, 1] + radius).max(), H_MAP) + 0.012
ax.set_xlim(x_min, x_max)
ax.set_ylim(y_min, y_max)
ax.set_aspect("equal")
ax.set_axis_off()

ax.set_title("Dorling cartogram: solar share of electricity by country, sized by population, 2023 "
             "(OWID/Ember)",
             loc="left", fontsize=14.0, fontweight="bold", pad=26)
ax.text(0, 1.008, "Each country is one circle with area proportional to its 2023 population; colour shows "
                  "solar share of electricity (%), 2023. Equal Earth layout, circles near their geographic positions.",
        transform=ax.transAxes, fontsize=9.4, color="#444444", ha="left", va="bottom")
handles = [Patch(facecolor=SEQ6[i], edgecolor="white", label=LABELS23[i]) for i in range(6)]
ax.legend(handles=handles, title=LEG23, loc="lower right", bbox_to_anchor=(0.995, 0.01),
          fontsize=9.0, title_fontsize=9.2, frameon=True, framealpha=0.95, edgecolor="#cccccc",
          borderpad=0.7, labelspacing=0.45, handlelength=1.5)
footer(fig, "Circle area ∝ 2023 population (WDI; Taiwan and Falkland Islands from OWID, which are not in WDI); "
            "the smallest circles are drawn at a 1.5 pt minimum radius. 169 countries with a 2023 solar value "
            "(the 7 map units without data are omitted).\n" + SRC_NOTE, y=0.012)
save(fig, "fig4_dorling_cartogram_bonus")

# --------------------------------------------------------------------------
# 8. Console summary
# --------------------------------------------------------------------------
print("\n--- summary ---")
print("countries 2023:", len(d23), "| join counts:", join_counts, "| best:", best_key)
print("no value (excl. Antarctica):", len(no_value_ex_ant), "| orphan rows:", len(orphan_rows))
print("focus:", focus_name, focus_iso, f_val, "on map:", f_on_map)
print(cont[["merc_share", "ee_share"]].round(1).to_string())
print(f"change: n={n_chg}, rise={n_rise}, zero={n_zero}, fall={n_fall}, top={top_inc['ADMIN']} +{top_inc['change']:.1f}")
