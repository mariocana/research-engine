"""The research desk's perimeter, enforced here (legacy CLI): since 15/12/2026 the perimeter that rules is the Lab's
`perimetro` setting; this module only reads the historical seed backtest-engine/lab/semi/perimetro_v1_2026-11-30.yaml.

What an agent is told in a prompt is a request; what this module refuses is a wall. So the
parts of the perimeter that can be checked are checked in code: which horizons are open,
which markets have data, how many new ideas may reach the measure in a month, and whether a
measure clears the floors of the idea's destination (prop or live).
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml
from pydantic import BaseModel, Field

MICRO = 10          # motore.misura reports media_per_trade per full contract
PERIMETRO_PATH = (Path(__file__).resolve().parents[3] / "backtest-engine" / "lab" / "semi"
                  / "perimetro_v1_2026-11-30.yaml")   # seed storico: il perimetro vero è nel Lab


class Horizon(BaseModel):
    attivo: bool
    cosa: str
    flat_a_fine_giornata: bool
    misura: str | None = None


class Market(BaseModel):
    dati: bool


class Destination(BaseModel):
    """What the idea is for. It sets the floors the measure is read against."""
    cosa: str
    errori_standard_min: float = Field(gt=0)
    dollari_al_giorno_per_micro_min: float | None = Field(default=None, ge=0)   # None: no floor
    media_per_trade_per_micro_da_guardare: float | None = Field(default=None, ge=0)   # printed, never kills
    dollari_al_giorno_per_micro_da_guardare: float | None = Field(default=None, ge=0)   # printed, never kills


class MeasureRules(BaseModel):
    periodo: tuple[str, str]
    idee_al_mese_max: int = Field(ge=1)


DEFAULT_DESTINATION = "prop"      # ideas registered before destinations existed were judged as prop


class Perimeter(BaseModel):
    orizzonti: dict[str, Horizon]
    mercati: dict[str, Market]
    destinazioni: dict[str, Destination]
    misura: MeasureRules

    def check_idea(self, horizon: str, market: str, destination: str = DEFAULT_DESTINATION) -> list[str]:
        """Why this idea is outside the perimeter; empty when it is inside."""
        out = []
        if destination not in self.destinazioni:
            out.append(f"destinazione {destination!r} sconosciuta: {sorted(self.destinazioni)}")
        h = self.orizzonti.get(horizon)
        if h is None:
            out.append(f"orizzonte {horizon!r} sconosciuto: {sorted(self.orizzonti)}")
        elif not h.attivo:
            out.append(f"orizzonte {horizon!r} spento nel perimetro")
        elif h.misura is None:
            out.append(f"orizzonte {horizon!r} acceso ma senza una misura: non si puo giudicare")
        m = self.mercati.get(market)
        if m is None:
            out.append(f"mercato {market!r} non nel perimetro: {sorted(self.mercati)}")
        elif not m.dati:
            out.append(f"mercato {market!r}: mancano i dati nel lake")
        return out

    def check_measure(self, metrics: dict, destination: str = DEFAULT_DESTINATION) -> list[str]:
        """Which floors of its destination the measure misses; empty when it clears them all."""
        r, out = self.destinazioni[destination], []
        es = metrics.get("errori_standard")
        if es is None or es < r.errori_standard_min:
            out.append(f"errori standard {es if es is None else round(es, 2)} < {r.errori_standard_min}")
        if r.dollari_al_giorno_per_micro_min is not None:
            d = metrics.get("dollari_al_giorno_per_micro")
            if d is None or d < r.dollari_al_giorno_per_micro_min:
                out.append(f"$ al giorno per micro {d if d is None else round(d, 2)} < {r.dollari_al_giorno_per_micro_min}")
        return out

    def to_watch(self, metrics: dict, destination: str = DEFAULT_DESTINATION) -> list[str]:
        """Numbers the destination asks to look at. They are printed and never close an idea."""
        r, out = self.destinazioni[destination], []
        m = metrics.get("media_per_trade")
        if r.media_per_trade_per_micro_da_guardare is not None and m is not None:
            out.append(f"media per trade ${m / MICRO:.2f} per micro, da confrontare con ${r.media_per_trade_per_micro_da_guardare:.2f}")
        d = metrics.get("dollari_al_giorno_per_micro")
        if r.dollari_al_giorno_per_micro_da_guardare is not None and d is not None:
            out.append(f"$ al giorno per micro {d:.2f}, da confrontare con {r.dollari_al_giorno_per_micro_da_guardare:.2f}")
        return out


def load_perimeter(path: Path | None = None) -> Perimeter:
    return Perimeter.model_validate(yaml.safe_load(Path(path or PERIMETRO_PATH).read_text()))


def this_month(now: datetime | None = None) -> str:
    return (now or datetime.now(timezone.utc)).strftime("%Y-%m")
