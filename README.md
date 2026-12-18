<div align="center">

# ☀️ Solar Power Across the World

### Mapping the 2023 solar share of electricity — joins, projections, change, and a Dorling cartogram

<br>

![Course](https://img.shields.io/badge/ECO346-Data%20Visualization%20for%20Economists-1f4e79?style=for-the-badge)
![Assignment](https://img.shields.io/badge/Assignment-3-e9a23b?style=for-the-badge)
![Session](https://img.shields.io/badge/Fall-2026-2a9d8f?style=for-the-badge)
![Due](https://img.shields.io/badge/Due-22%20Dec%202026-c1121f?style=for-the-badge)
![Language](https://img.shields.io/badge/Python-3.13-3776ab?style=for-the-badge&logo=python&logoColor=white)

<br>

**Ahmad Muaaz** · FA24-BED-009 · Section A
*COMSATS University Islamabad, Lahore Campus*

</div>

---

## At a Glance

| | |
|---|---|
| **Focus country** | **American Samoa (ASM)** — `k = ((9 − 1) mod 217) + 1 = 9` |
| **2023 solar share** | **0.0%** of electricity generation (no map unit) |
| **Best join key** | `ISO_A3_EH` — **169 of 177** map units receive a value |
| **Mapped units with no data** | **7** (excluding Antarctica) |
| **Largest increase, 2013–2023** | **Palestine, +40.0 pp** (0.0% → 40.0%) |
| **Only fall, 2013–2023** | **Slovakia, −0.004 pp** (2.070% → 2.066%) |
| **Bonus** | Dorling cartogram, circles sized by 2023 population — **included** |

> **One-sentence takeaway:** land area is a misleading denominator for solar progress — the equal-area projection and the population-weighted cartogram each tell a different story from a standard Web Mercator map.

---

## Contents

1. [Repository Map](#repo-map)
2. [Reproduce the Analysis](#reproduce)
3. [Data and Definitions](#data)
4. [Question 1 — Joining Data to a World Map](#q1)
5. [Question 2 — Projections Change What a Map Says](#q2)
6. [Question 3 — Mapping Change](#q3)
7. [Bonus — Dorling Cartogram](#bonus)
8. [Figure Index](#figures)

---

<a id="repo-map"></a>
## Repository Map

```text
ECO346-A3-FA24-BED-009/
├── code/
│   ├── a3_analysis.py                    # full reproducible pipeline (reads data from the course repo)
│   └── outputs/
│       ├── q1_join_keys.csv              # map units receiving a value, by join key
│       ├── q1_map_units_without_value.csv
│       ├── q1_data_rows_without_map_unit.csv
│       ├── q2_continent_area_shares.csv  # Web Mercator vs Equal Earth area shares
│       ├── q3_change_2013_2023.csv       # 2013, 2023 and change for 169 mapped countries
│       └── bonus_cartogram_input.csv     # 2023 share + population used for the Dorling cartogram
├── figures/                              # all SVG
│   ├── fig1_solar_2023_equal_earth.svg
│   ├── fig2_mercator_vs_equal_earth.svg
│   ├── fig3_change_2013_2023_diverging.svg
│   └── fig4_dorling_cartogram_bonus.svg
└── README.md                             # this file — written answers
```

<a id="reproduce"></a>
## Reproduce the Analysis

```bash
pip install pandas numpy geopandas pyogrio shapely pyproj matplotlib
python code/a3_analysis.py
```

**Google Colab:** `!git clone <this repo>` · `!pip -q install geopandas pyogrio` · then either `!python code/a3_analysis.py` or paste the file into a cell (it works without `__file__`).

<a id="data"></a>
## Data and Definitions

Every file is read directly from the course repository — no local copies.

| File | Content | URL |
|---|---|---|
| `geo/world_ne110.gpkg` | World map, 177 units | `…/DVTE/main/data/geo/world_ne110.gpkg` |
| `external/owid_energy_solar.csv` | Solar share of electricity, by country and year | `…/DVTE/main/data/external/owid_energy_solar.csv` |
| `countries.csv` | 217 economies used to pick the focus country | `…/DVTE/main/data/countries.csv` |
| `wdi_multi.csv` | Population, 2023 (bonus only) | `…/DVTE/main/data/wdi_multi.csv` |

**Design rules applied to every map:** the title names the variable, year and source; the legend carries units; the projection is stated on the figure; areas with no data are gray and labelled **No data**; Antarctica is omitted. The ocean is pale blue so that the white *no change* class in the diverging map still reads as land.

---

<a id="q1"></a>
## Question 1 — Joining Data to a World Map `[20 marks]`

### 1.1 Countries remaining in 2023

From `owid_energy_solar.csv`, keep `year == 2023` and rows with a non-missing `solar_share_elec`, then drop rows whose `iso_code` is empty (regional/income aggregates such as "World", "ASEAN (Ember)") or begins with `OWID_`.

> **Result: 210 countries remain** — 210 unique `iso_code` values. Of 293 rows for 2023, 248 carry a value and 38 of those are aggregates with an empty `iso_code`.

### 1.2 Three joins to the map (177 map units)

| Join key | Map units receiving a value | Share |
|---|---:|---:|
| `ISO_A3` | **167** | 94.4% |
| `ISO_A3_EH` | **169** | 95.5% |
| `ADM0_A3` | **167** | 94.4% |

**Best key: `ISO_A3_EH`** (169 of 177). `ISO_A3` fails for France and Norway (value `-99` in this Natural Earth file); `ADM0_A3` matches those two but uses different codes for Palestine (`PSX` vs `PSE`) and South Sudan (`SDS` vs `SSD`), so it also reaches only 167.

### 1.3 Anti-joins with the best key (`ISO_A3_EH`)

**Map units with no value (excluding Antarctica): 7**

| Map unit | `ISO_A3_EH` | Continent |
|---|---|---|
| Western Sahara | ESH | Africa |
| French Southern and Antarctic Lands | ATF | Seven seas (open ocean) |
| Lesotho | LSO | Africa |
| Ukraine | UKR | Europe |
| Northern Cyprus | -99 | Asia |
| Somaliland | -99 | Africa |
| Kosovo | -99 | Europe |

*Antarctica is the 8th unit with no value and is excluded from the list.*

**Data rows that find no map unit: 41** (210 − 169). Full list: `code/outputs/q1_data_rows_without_map_unit.csv`.

**Why ISO_A3 misses two large countries, and why most unmatched data rows are small countries (60 words):**

> ISO_A3 stores −99 for France and Norway in this Natural Earth file, so two large countries fail to match. The 41 unmatched data rows are mostly small states and territories (Hong Kong, Singapore, Bahrain, Malta, Mauritius, Macao, Maldives and similar islands) that the 177-unit map does not show separately at 1:110m scale, so they have no map unit to join.

### 1.4 Focus country

**k = 9 → American Samoa (ASM).**

| Item | Value |
|---|---|
| 2023 solar share of electricity | **0.0%** |
| Map unit after the join | **None** |
| Change 2013–2023 | **No change can be computed** (no map unit) |

*Why no map unit (one sentence):* American Samoa is a small Pacific island territory that is not one of the 177 units in the Natural Earth 1:110m world map, so the join cannot give it a value on the map.

### 1.5 Map of the 2023 solar share (Equal Earth)

![Figure 1 — Solar share of electricity by country, 2023, Equal Earth projection](figures/fig1_solar_2023_equal_earth.svg)

*Equal Earth projection, Antarctica omitted, 6-class sequential palette (ColorBrewer YlOrRd, breaks 1 / 2.5 / 5 / 10 / 20 / 40 %), gray for the 7 mapped units without a 2023 value.*

---

<a id="q2"></a>
## Question 2 — Projections Change What a Map Says `[15 marks]`

### 2.1 Continent share of total area (%), excluding Antarctica

| Continent | Web Mercator (EPSG:3857) | Equal Earth (EPSG:8857) |
|---|---:|---:|
| Africa | 10.2 | 22.2 |
| Asia | 14.4 | 23.1 |
| Europe | 31.1 | 17.1 |
| North America | 34.6 | 18.1 |
| South America | 6.4 | 13.2 |
| Oceania | 3.3 | 6.3 |
| Seven seas (open ocean) | 0.0 | 0.0 |

*Shares come from projected polygon areas of the 176 units that are not Antarctica (m², `make_valid()` applied first); rounded to one decimal, so columns may not add to exactly 100.0.*

### 2.2 The Question 1 map in both projections

![Figure 2 — Web Mercator (left) beside Equal Earth (right)](figures/fig2_mercator_vs_equal_earth.svg)

*Panel A is Web Mercator (EPSG:3857); panel B is Equal Earth (EPSG:8857). Same variable, year, classes, palette and one shared legend — only the projection differs.*

### 2.3 Which projection a choropleth should use (73 words)

> A choropleth should use Equal Earth. Equal Earth keeps area honest: Africa covers 22.2% of mapped land there but only 10.2% in Web Mercator, while Europe jumps from 17.1% to 31.1%, almost double its true share. Because a choropleth asks readers to judge values by coloured area, Mercator's high-latitude stretching makes Europe and North America look more important than they are and shrinks Africa, so Equal Earth's equal-area geometry matches the visual encoding.

---

<a id="q3"></a>
## Question 3 — Mapping Change `[15 marks]`

### 3.1 Change in solar share, 2023 minus 2013

| Item | Result |
|---|---|
| Countries on the map with a value in both years (a change) | **169** |
| Countries showing a fall | **1** — Slovakia (2.070% → 2.066%, **−0.004 pp**) |
| Countries showing a rise | 148 |
| Countries with no change (0.0 in both years) | 20 |
| Largest increase | **Palestine, +40.0 pp** (0.0% → 40.0%) |
| Change for the focus country (American Samoa) | **No change can be computed** — no map unit |

*Next largest increases: Namibia +25.5 pp (1.5% → 27.0%), Lebanon +22.3 pp, Chile +20.1 pp, El Salvador +20.1 pp.*

### 3.2 Palette choice and the map

**Choice: a diverging palette** — blue for falls, white for no change, five red classes for rises — because the variable is a signed change with a meaningful zero. Breaks: fell (below 0) | no change (0.0) | 0–2 | 2–5 | 5–10 | 10–20 | 20–40 pp.

![Figure 3 — Change in solar share of electricity, 2013–2023, diverging palette](figures/fig3_change_2013_2023_diverging.svg)

*Equal Earth projection, Antarctica omitted, gray for the 7 mapped units without a 2023 value.*

### 3.3 Defence of the diverging palette (71 words)

> Change has a meaningful zero and both signs, so a diverging palette is right: of the 169 mapped countries with a change, 148 rise, 20 are unchanged and one falls (Slovakia, −0.004 pp). A sequential palette would have treated zero as the light end of a single "increase" ramp, so unchanged countries would look like tiny increases and Slovakia's fall would be coloured as a small rise, hiding the only decline.

---

<a id="bonus"></a>
## Bonus — Dorling Cartogram `[up to 5 marks]`

![Figure 4 — Dorling cartogram of the 2023 solar share, circles sized by population](figures/fig4_dorling_cartogram_bonus.svg)

**Method.** Each of the 169 countries with a 2023 value is one circle whose area is proportional to its 2023 population (`wdi_multi.csv`; Taiwan and the Falkland Islands are not in WDI, so OWID's 2023 population is used for those two). Circles sit near their geographic representative points on an Equal Earth layout and are pushed apart by a force-directed Dorling algorithm until none overlap. Colour uses the same six solar-share classes as the Question 1 map; the size key gives 10 million, 100 million and 1 billion reference circles. Circles below a 1.5 pt radius are drawn at that minimum so microstates stay visible.

**What the cartogram shows that the Question 1 map hides (69 words):**

> The area map gives each country space by land, so Russia, Canada and Australia dominate while populous countries shrink. Sized by population, India and China become the largest circles, showing that most people live where solar still supplies little: India 6.0%, China 6.2%, Indonesia 0.2%, Nigeria 0.3%. Sparsely populated leaders such as Australia (16.5%) and Namibia (27.0%) shrink to small circles, so progress is concentrated where few people live.

---

<a id="figures"></a>
## Figure Index

| Figure | File | What it shows |
|---|---|---|
| **1** | `fig1_solar_2023_equal_earth.svg` | 2023 solar share of electricity, Equal Earth, sequential 6-class palette, gray no data |
| **2** | `fig2_mercator_vs_equal_earth.svg` | Same map in Web Mercator beside Equal Earth, one shared legend |
| **3** | `fig3_change_2013_2023_diverging.svg` | Change 2013–2023 in percentage points, diverging palette centred on zero |
| **4** | `fig4_dorling_cartogram_bonus.svg` | Bonus: Dorling cartogram, circles sized by 2023 population, coloured by 2023 solar share |

---

<div align="center">

*ECO346 · Assignment 3 · Fall 2026 · Section A · Ahmad Muaaz (FA24-BED-009)*

</div>
