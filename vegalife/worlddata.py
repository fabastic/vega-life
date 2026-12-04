"""World Bank figures for each society's representative country (round 21), read through the WDI API on 2026-12-04.

  fertility    SP.DYN.TFRT.IN     births per woman
  under5       SH.DYN.MORT        deaths before 5 per 1,000 live births
  women_work   SL.TLF.CACT.FE.ZS  labour force participation, women 15+, % (ILO modelled estimate)
  tertiary     SE.TER.ENRR        tertiary school enrolment, % gross (can exceed 100)
  le_men       SP.DYN.LE00.MA.IN  life expectancy at birth, men
  le_women     SP.DYN.LE00.FE.IN  life expectancy at birth, women
  suicide_men, suicide_women  SH.STA.SUIC.MA.P5 / FE.P5  per 100,000, age-standardised (2021)
  alcohol      SH.ALC.PCAP.LI     litres of pure alcohol per adult 15+ (2019-2020)
  diabetes     SH.STA.DIAB.ZS     % of adults 20-79 (2024)
  unemployment SL.UEM.TOTL.ZS     % of the labour force (ILO modelled, 2025)
  internet     IT.NET.USER.ZS     % of people using the internet (2024-2025)
  urban        SP.URB.TOTL.IN.ZS  % living in urban areas (2025)
  over65       SP.POP.65UP.TO.ZS  % aged 65+ (2025)
  health_spend SH.XPD.CHEX.GD.ZS  current health spending, % of GDP (2023-2024)
  gdp_ppp      NY.GDP.PCAP.PP.CD  GDP per head, PPP, current international $ (2025)
  migrants     SM.POP.TOTL.ZS     international migrant stock, % of population (2024)
  gini         SI.POV.GINI        income Gini index (latest year 2013-2025; missing for SAU, SGP, NZL)
  poverty      SI.POV.DDAY        % below the international poverty line (same years and gaps)
  (rounds 51-53 and 78-79, read the same day)
Attribution (World Bank terms, CC BY 4.0): The World Bank: World Development Indicators. Several series come from
third parties named in each indicator's metadata (UNODC, WHO, UN WPP); see bibliography.md, Licences and attribution.
Years: fertility 2024; under5 2024; women_work 2025; tertiary 2011-2025; le_men 2024; le_women 2024. Homicide and overall life expectancy are in society.COUNTRY (round 12.4).
"""
from __future__ import annotations

from functools import lru_cache

WB = {
    "AUS": dict(fertility=1.5, under5=3.6, women_work=62.5, tertiary=108.4, le_men=81.1, le_women=85.1, suicide_men=19.5, suicide_women=6.7, alcohol=10.3, diabetes=7.4, unemployment=4.1, internet=96.1, urban=87.7, over65=18.1, health_spend=10.4, gdp_ppp=71934.4, migrants=30.4, gini=33.8, poverty=0.9),
    "BGD": dict(fertility=2.1, under5=30.5, women_work=38.6, tertiary=23.7, le_men=73.3, le_women=76.7, suicide_men=3.6, suicide_women=2, alcohol=0.1, diabetes=13.2, unemployment=3.8, internet=53.4, urban=33.2, over65=6.7, health_spend=2.2, gdp_ppp=10153.7, migrants=1.7, gini=30.9, poverty=5.9),
    "BRA": dict(fertility=1.6, under5=14.2, women_work=53.4, tertiary=69.7, le_men=73.0, le_women=79.1, suicide_men=11.4, suicide_women=3.9, alcohol=7.7, diabetes=10.6, unemployment=6.0, internet=84.5, urban=88.2, over65=11.5, health_spend=9.7, gdp_ppp=23433.3, migrants=0.7, gini=50.3, poverty=3),
    "CAN": dict(fertility=1.2, under5=5.4, women_work=60.2, tertiary=76.3, le_men=80.0, le_women=84.3, suicide_men=14.2, suicide_women=4.8, alcohol=9.9, diabetes=7.7, unemployment=6.9, internet=94.4, urban=82.9, over65=20.3, health_spend=11.3, gdp_ppp=66745.8, migrants=22.2, gini=31.5, poverty=0.3),
    "CHN": dict(fertility=1.0, under5=5.7, women_work=59.1, tertiary=76.9, le_men=75.2, le_women=81.0, suicide_men=10.3, suicide_women=7.5, alcohol=4.6, diabetes=11.9, unemployment=4.6, internet=91.6, urban=66.3, over65=14.9, health_spend=5.9, gdp_ppp=29333.3, migrants=0.1, gini=36, poverty=0),
    "DEU": dict(fertility=1.4, under5=3.7, women_work=55.3, tertiary=76.7, le_men=78.5, le_women=83.2, suicide_men=18.4, suicide_women=7.6, alcohol=11.8, diabetes=7.8, unemployment=3.7, internet=93.5, urban=82.1, over65=23.7, health_spend=12.3, gdp_ppp=75406.7, migrants=19.8, gini=33.7, poverty=0.7),
    "EGY": dict(fertility=2.7, under5=22.4, women_work=18.5, tertiary=38.0, le_men=69.7, le_women=74.0, suicide_men=0.9, suicide_women=0.3, alcohol=0.1, diabetes=22.4, unemployment=6.8, internet=74.6, urban=42.9, over65=5.3, health_spend=4.9, gdp_ppp=20204.0, migrants=1, gini=28.5, poverty=1.4),
    "FIN": dict(fertility=1.2, under5=2.4, women_work=56.5, tertiary=110.3, le_men=79.8, le_women=85, suicide_men=20.5, suicide_women=8.8, alcohol=9.1, diabetes=6.9, unemployment=9.5, internet=93.7, urban=74.5, over65=24.2, health_spend=10.5, gdp_ppp=65884.5, migrants=9.2, gini=27.4, poverty=0.2),
    "FJI": dict(fertility=2.3, under5=29.1, women_work=38.5, tertiary=75.0, le_men=65.5, le_women=69.5, suicide_men=11.2, suicide_women=5.3, alcohol=3.6, diabetes=16.6, unemployment=5.3, internet=74.7, urban=59.5, over65=6.6, health_spend=3.6, gdp_ppp=16337.6, migrants=1.5, gini=30.7, poverty=4.7),
    "FRA": dict(fertility=1.6, under5=4.3, women_work=51.5, tertiary=71.5, le_men=80.2, le_women=85.9, suicide_men=24.1, suicide_women=9.5, alcohol=10.3, diabetes=6.5, unemployment=7.5, internet=88.7, urban=78.8, over65=22.5, health_spend=11.5, gdp_ppp=63975.4, migrants=13.8, gini=31.8, poverty=0.1),
    "GBR": dict(fertility=1.6, under5=4.7, women_work=57.3, tertiary=80.4, le_men=79.5, le_women=83.3, suicide_men=14.7, suicide_women=4.6, alcohol=10.7, diabetes=7.4, unemployment=4.7, internet=95.5, urban=83.3, over65=19.7, health_spend=11.1, gdp_ppp=64606.5, migrants=17.1, gini=32.4, poverty=0.4),
    "IDN": dict(fertility=2.1, under5=17.7, women_work=53.7, tertiary=44.9, le_men=69.2, le_women=73.4, suicide_men=1.5, suicide_women=0.9, alcohol=0.1, diabetes=11.3, unemployment=3.2, internet=72.8, urban=59.4, over65=7.5, health_spend=2.7, gdp_ppp=17659.8, migrants=0.2, gini=34.4, poverty=3.7),
    "IND": dict(fertility=2.0, under5=26.6, women_work=32.4, tertiary=34.4, le_men=70.7, le_women=73.9, suicide_men=13.8, suicide_women=11.2, alcohol=4.1, diabetes=10.5, unemployment=4.2, internet=70, urban=35.7, over65=7.4, health_spend=3.3, gdp_ppp=11747.9, migrants=0.3, gini=23, poverty=2.6),
    "IRN": dict(fertility=1.7, under5=11.3, women_work=14.0, tertiary=58.7, le_men=76.0, le_women=79.8, suicide_men=5.8, suicide_women=2.3, alcohol=0.5, diabetes=9, unemployment=8.3, internet=85.3, urban=77.4, over65=8.6, health_spend=6.0, gdp_ppp=19699.2, migrants=4.2, gini=35.9, poverty=2.5),
    "ITA": dict(fertility=1.2, under5=2.7, women_work=40.8, tertiary=75.9, le_men=82, le_women=86, suicide_men=10.5, suicide_women=3.6, alcohol=7.0, diabetes=7.7, unemployment=6.4, internet=89.2, urban=69.7, over65=25.1, health_spend=8.4, gdp_ppp=62802.5, migrants=11, gini=34.3, poverty=0.9),
    "JAM": dict(fertility=1.4, under5=17.8, women_work=63.0, tertiary=26.2, le_men=69.1, le_women=74.1, suicide_men=3.0, suicide_women=0.4, alcohol=3.1, diabetes=12.5, unemployment=3.3, internet=90.1, urban=59.4, over65=8.6, health_spend=7.6, gdp_ppp=13291.3, migrants=0.8, gini=39.9, poverty=1.4),
    "JPN": dict(fertility=1.1, under5=2.4, women_work=55.9, tertiary=64.5, le_men=81.1, le_women=87.1, suicide_men=23.6, suicide_women=11.5, alcohol=6.4, diabetes=8.1, unemployment=2.5, internet=85.5, urban=92.3, over65=30.0, health_spend=10.7, gdp_ppp=55421.9, migrants=2.8, gini=32.3, poverty=1.2),
    "KEN": dict(fertility=3.2, under5=38.8, women_work=63.0, tertiary=10.4, le_men=61.6, le_women=66.1, suicide_men=6.7, suicide_women=2.5, alcohol=2.5, diabetes=3.1, unemployment=5.4, internet=35.0, urban=32.2, over65=3.0, health_spend=4.4, gdp_ppp=7015.9, migrants=1.8, gini=38.5, poverty=45.5),
    "KOR": dict(fertility=0.7, under5=2.8, women_work=56.8, tertiary=111.9, le_men=80.8, le_women=86.6, suicide_men=38.2, suicide_women=16.9, alcohol=7.8, diabetes=9.6, unemployment=2.7, internet=97.9, urban=81.2, over65=20.3, health_spend=8.7, gdp_ppp=63124.9, migrants=3.5, gini=32.9, poverty=0.1),
    "MAR": dict(fertility=2.2, under5=15.7, women_work=19.7, tertiary=48.2, le_men=73.3, le_women=77.8, suicide_men=3.4, suicide_women=2.4, alcohol=0.5, diabetes=11.9, unemployment=9, internet=91.2, urban=63.1, over65=8.5, health_spend=6.1, gdp_ppp=11111.7, migrants=0.3, gini=39.5, poverty=3.7),
    "MEX": dict(fertility=1.9, under5=13.1, women_work=47.5, tertiary=48.2, le_men=72.4, le_women=78.0, suicide_men=11.6, suicide_women=2.6, alcohol=4.8, diabetes=16.4, unemployment=2.7, internet=83.1, urban=80.0, over65=8.5, health_spend=5.5, gdp_ppp=25868.5, migrants=1.3, gini=42.6, poverty=1.6),
    "MYS": dict(fertility=1.5, under5=8.3, women_work=51.6, tertiary=38.5, le_men=74.4, le_women=79.5, suicide_men=8.8, suicide_women=2.2, alcohol=0.7, diabetes=21.1, unemployment=3.8, internet=98.0, urban=77.4, over65=8.0, health_spend=4.0, gdp_ppp=41497.7, migrants=10.7, gini=40.7, poverty=0),
    "NGA": dict(fertility=4.4, under5=115.6, women_work=80.7, tertiary=9.7, le_men=54.3, le_women=54.9, suicide_men=8.4, suicide_women=1.5, alcohol=3.8, diabetes=3, unemployment=3.1, internet=41.2, urban=63.8, over65=3.1, health_spend=4.2, gdp_ppp=9531.6, migrants=0.6, gini=33.9, poverty=41.8),
    "NOR": dict(fertility=1.4, under5=2.5, women_work=62.1, tertiary=95.5, le_men=81.6, le_women=84.8, suicide_men=18.9, suicide_women=7.4, alcohol=7.4, diabetes=4.8, unemployment=4.6, internet=99, urban=83.6, over65=19.1, health_spend=9.4, gdp_ppp=104043.7, migrants=18.2, gini=26.5, poverty=0.2),
    "NZL": dict(fertility=1.6, under5=4.7, women_work=66.1, tertiary=77.2, le_men=80.4, le_women=83.7, suicide_men=17.9, suicide_women=6.1, alcohol=10.0, diabetes=6.7, unemployment=5.1, internet=93.5, urban=84.0, over65=17.6, health_spend=10.1, gdp_ppp=57350.4, migrants=28.2),
    "PAK": dict(fertility=3.5, under5=56, women_work=24.0, tertiary=10.9, le_men=65.5, le_women=70.3, suicide_men=8.0, suicide_women=3.2, alcohol=0.1, diabetes=31.4, unemployment=5.4, internet=57.3, urban=39.5, over65=4.4, health_spend=2.5, gdp_ppp=6573.4, migrants=1.7, gini=33.5, poverty=23),
    "PER": dict(fertility=2.0, under5=12.9, women_work=65.0, tertiary=71.2, le_men=75.6, le_women=80.3, suicide_men=2.3, suicide_women=0.8, alcohol=6.5, diabetes=6.4, unemployment=5.1, internet=82.0, urban=85.6, over65=9.5, health_spend=5.6, gdp_ppp=18816.1, migrants=5.4, gini=40.1, poverty=5.1),
    "PHL": dict(fertility=1.9, under5=26.5, women_work=50.5, tertiary=47.4, le_men=67.0, le_women=73.0, suicide_men=5.2, suicide_women=1.8, alcohol=5.7, diabetes=7.5, unemployment=2.2, internet=67.3, urban=55.8, over65=5.7, health_spend=5.1, gdp_ppp=12577.0, migrants=0.1, gini=39.3, poverty=5.3),
    "POL": dict(fertility=1.1, under5=4.2, women_work=51.6, tertiary=80.9, le_men=74.8, le_women=82.2, suicide_men=24.1, suicide_women=3.8, alcohol=11.7, diabetes=8.1, unemployment=3.0, internet=88.6, urban=60.1, over65=20.8, health_spend=8.1, gdp_ppp=54262.4, migrants=4.5, gini=28.5, poverty=0.2),
    "RUS": dict(fertility=1.4, under5=5.2, women_work=54.5, tertiary=60.4, le_men=68.3, le_women=78.9, suicide_men=36.7, suicide_women=8.1, alcohol=10.5, diabetes=5.9, unemployment=2.1, internet=94.4, urban=75.3, over65=17.8, health_spend=7.0, gdp_ppp=49568.1, migrants=5.3, gini=33, poverty=0.1),
    "SAU": dict(fertility=2.3, under5=6, women_work=33.6, tertiary=83.9, le_men=77.3, le_women=81.3, suicide_men=1.1, suicide_women=0.7, alcohol=0, diabetes=23.1, unemployment=3.0, internet=100, urban=84.6, over65=3.1, health_spend=5.7, gdp_ppp=73783.6, migrants=40.3),
    "SGP": dict(fertility=1.0, under5=2.7, women_work=63.6, tertiary=97.3, le_men=81.2, le_women=85.6, suicide_men=11.1, suicide_women=4.9, alcohol=1.8, diabetes=11.4, unemployment=2.8, internet=94.4, urban=100, over65=14.2, health_spend=4.5, gdp_ppp=163354.0, migrants=48.7),
    "SRB": dict(fertility=1.6, under5=5.4, women_work=52.6, tertiary=70.6, le_men=73.7, le_women=78.3, suicide_men=23.0, suicide_women=8.0, alcohol=7.9, diabetes=10.5, unemployment=7.1, internet=87.7, urban=62.6, over65=23.1, health_spend=8.0, gdp_ppp=33909.8, migrants=10.6, gini=32.8, poverty=1.1),
    "USA": dict(fertility=1.6, under5=6.5, women_work=56.3, tertiary=79.4, le_men=76.5, le_women=81.4, suicide_men=24.7, suicide_women=6.5, alcohol=9.9, diabetes=13.7, unemployment=4.2, internet=94.7, urban=80.2, over65=18.4, health_spend=16.7, gdp_ppp=90026.5, migrants=15.2, gini=41.8, poverty=1.1),
    "ZAF": dict(fertility=2.2, under5=35.1, women_work=49.9, tertiary=23.5, le_men=62.8, le_women=69.8, suicide_men=35.4, suicide_women=9.9, alcohol=7.1, diabetes=7.2, unemployment=32.4, internet=78.4, urban=63.8, over65=6.9, health_spend=8.9, gdp_ppp=15905.7, migrants=4.1, gini=54.1, poverty=17.4),
}


@lru_cache(maxsize=None)
def mean(key: str) -> float:
    """The average over the societies the simulator draws (regions equally likely, societies by weight)."""
    from .society import COUNTRY, SOCIETIES
    return sum(o["weight"] * WB[COUNTRY[o["name"]][0]][key] for v in SOCIETIES.values() for o in v) / len(SOCIETIES)


def ratio(p, key: str, ref: float = 0.0, lo: float = 0.2, hi: float = 3.0) -> float:
    """His country's figure over `ref` (the simulator's average society when ref is 0), clipped: the multiplier the
    rounds 22-53 apply. 1 for a life with no society yet."""
    soc = getattr(p, "society", None)
    if soc is None:
        return 1.0
    v = of(soc.name, key, -1.0)
    if v < 0:
        return 1.0
    r = v / (ref or mean(key))
    return lo if r < lo else hi if r > hi else r


def of(society_name: str, key: str, default: float = 0.0) -> float:
    from .society import COUNTRY
    row = COUNTRY.get(society_name)
    return WB[row[0]][key] if row else default
