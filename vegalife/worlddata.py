"""World Bank figures for each society's representative country (round 21), read through the WDI API on 2026-12-04.

  fertility    SP.DYN.TFRT.IN     births per woman
  under5       SH.DYN.MORT        deaths before 5 per 1,000 live births
  women_work   SL.TLF.CACT.FE.ZS  labour force participation, women 15+, % (ILO modelled estimate)
  tertiary     SE.TER.ENRR        tertiary school enrolment, % gross (can exceed 100)
  le_men       SP.DYN.LE00.MA.IN  life expectancy at birth, men
  le_women     SP.DYN.LE00.FE.IN  life expectancy at birth, women
Years: fertility 2024; under5 2024; women_work 2025; tertiary 2011-2025; le_men 2024; le_women 2024. Homicide and overall life expectancy are in society.COUNTRY (round 12.4).
"""
from __future__ import annotations

from functools import lru_cache

WB = {
    "AUS": dict(fertility=1.5, under5=3.6, women_work=62.5, tertiary=108.4, le_men=81.1, le_women=85.1),
    "BGD": dict(fertility=2.1, under5=30.5, women_work=38.6, tertiary=23.7, le_men=73.3, le_women=76.7),
    "BRA": dict(fertility=1.6, under5=14.2, women_work=53.4, tertiary=69.7, le_men=73.0, le_women=79.1),
    "CAN": dict(fertility=1.2, under5=5.4, women_work=60.2, tertiary=76.3, le_men=80.0, le_women=84.3),
    "CHN": dict(fertility=1.0, under5=5.7, women_work=59.1, tertiary=76.9, le_men=75.2, le_women=81.0),
    "DEU": dict(fertility=1.4, under5=3.7, women_work=55.3, tertiary=76.7, le_men=78.5, le_women=83.2),
    "EGY": dict(fertility=2.7, under5=22.4, women_work=18.5, tertiary=38.0, le_men=69.7, le_women=74.0),
    "FIN": dict(fertility=1.2, under5=2.4, women_work=56.5, tertiary=110.3, le_men=79.8, le_women=85),
    "FJI": dict(fertility=2.3, under5=29.1, women_work=38.5, tertiary=75.0, le_men=65.5, le_women=69.5),
    "FRA": dict(fertility=1.6, under5=4.3, women_work=51.5, tertiary=71.5, le_men=80.2, le_women=85.9),
    "GBR": dict(fertility=1.6, under5=4.7, women_work=57.3, tertiary=80.4, le_men=79.5, le_women=83.3),
    "IDN": dict(fertility=2.1, under5=17.7, women_work=53.7, tertiary=44.9, le_men=69.2, le_women=73.4),
    "IND": dict(fertility=2.0, under5=26.6, women_work=32.4, tertiary=34.4, le_men=70.7, le_women=73.9),
    "IRN": dict(fertility=1.7, under5=11.3, women_work=14.0, tertiary=58.7, le_men=76.0, le_women=79.8),
    "ITA": dict(fertility=1.2, under5=2.7, women_work=40.8, tertiary=75.9, le_men=82, le_women=86),
    "JAM": dict(fertility=1.4, under5=17.8, women_work=63.0, tertiary=26.2, le_men=69.1, le_women=74.1),
    "JPN": dict(fertility=1.1, under5=2.4, women_work=55.9, tertiary=64.5, le_men=81.1, le_women=87.1),
    "KEN": dict(fertility=3.2, under5=38.8, women_work=63.0, tertiary=10.4, le_men=61.6, le_women=66.1),
    "KOR": dict(fertility=0.7, under5=2.8, women_work=56.8, tertiary=111.9, le_men=80.8, le_women=86.6),
    "MAR": dict(fertility=2.2, under5=15.7, women_work=19.7, tertiary=48.2, le_men=73.3, le_women=77.8),
    "MEX": dict(fertility=1.9, under5=13.1, women_work=47.5, tertiary=48.2, le_men=72.4, le_women=78.0),
    "MYS": dict(fertility=1.5, under5=8.3, women_work=51.6, tertiary=38.5, le_men=74.4, le_women=79.5),
    "NGA": dict(fertility=4.4, under5=115.6, women_work=80.7, tertiary=9.7, le_men=54.3, le_women=54.9),
    "NOR": dict(fertility=1.4, under5=2.5, women_work=62.1, tertiary=95.5, le_men=81.6, le_women=84.8),
    "NZL": dict(fertility=1.6, under5=4.7, women_work=66.1, tertiary=77.2, le_men=80.4, le_women=83.7),
    "PAK": dict(fertility=3.5, under5=56, women_work=24.0, tertiary=10.9, le_men=65.5, le_women=70.3),
    "PER": dict(fertility=2.0, under5=12.9, women_work=65.0, tertiary=71.2, le_men=75.6, le_women=80.3),
    "PHL": dict(fertility=1.9, under5=26.5, women_work=50.5, tertiary=47.4, le_men=67.0, le_women=73.0),
    "POL": dict(fertility=1.1, under5=4.2, women_work=51.6, tertiary=80.9, le_men=74.8, le_women=82.2),
    "RUS": dict(fertility=1.4, under5=5.2, women_work=54.5, tertiary=60.4, le_men=68.3, le_women=78.9),
    "SAU": dict(fertility=2.3, under5=6, women_work=33.6, tertiary=83.9, le_men=77.3, le_women=81.3),
    "SGP": dict(fertility=1.0, under5=2.7, women_work=63.6, tertiary=97.3, le_men=81.2, le_women=85.6),
    "SRB": dict(fertility=1.6, under5=5.4, women_work=52.6, tertiary=70.6, le_men=73.7, le_women=78.3),
    "USA": dict(fertility=1.6, under5=6.5, women_work=56.3, tertiary=79.4, le_men=76.5, le_women=81.4),
    "ZAF": dict(fertility=2.2, under5=35.1, women_work=49.9, tertiary=23.5, le_men=62.8, le_women=69.8),
}


@lru_cache(maxsize=None)
def mean(key: str) -> float:
    """The average over the societies the simulator draws (regions equally likely, societies by weight)."""
    from .society import COUNTRY, SOCIETIES
    return sum(o["weight"] * WB[COUNTRY[o["name"]][0]][key] for v in SOCIETIES.values() for o in v) / len(SOCIETIES)


def of(society_name: str, key: str, default: float = 0.0) -> float:
    from .society import COUNTRY
    row = COUNTRY.get(society_name)
    return WB[row[0]][key] if row else default
