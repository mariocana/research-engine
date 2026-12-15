"""I comandi del desk di ricerca. Li chiama la skill /ricerca; il disegno è in .claude/skills/ricerca/desk_ricerca.md.

    ricerca fonti <id>          il muro: cosa c'è in idee/<id>/fonti/ prima che un agente la legga.
                                Rifiuta se trova una nostra misura; elenca i numeri di
                                performance da controllare a mano
    ricerca status              le idee del registro congelato, a che punto erano, e i conti
    ricerca pagina [--port P]   la pagina delle idee e del registro, in sola lettura (127.0.0.1:8001)

Le idee nascono e si misurano nel Lab (backtest-engine/lab/cliente.py idea, run): il perimetro è là.
Quello che un agente legge in un prompt è una richiesta; quello che questi comandi rifiutano
è un muro. Il verdetto sulla strategia non è qui: è di /lab e della pipeline.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ricerca.fonti import scan, sezioni
from ricerca.registry import Registry

LAB = Path(__file__).resolve().parents[3]
IDEE = LAB / "research-engine" / "idee"

STAGES = (("hypothesis.md", "ipotesi"), ("critique.md", "critica"), ("misura.json", "misurata"),
          ("dossier.md", "dossier"), ("KILLED", "uccisa"))


def _dir(idea: str) -> Path:
    return IDEE / idea


def cmd_fonti(a):
    d = _dir(a.id) / "fonti"
    if not d.exists():
        print(f"research-engine/idee/{a.id}/fonti non esiste: nessuna fonte da controllare")
        return
    nostre, numeri, non_letti = scan(d)
    corta = lambda r: r if len(r) <= 150 else r[:147] + "..."
    if numeri:
        print(f"numeri di performance, {len(numeri)} righe: controlla che li dichiari la fonte e non noi")
        for f, i, r in numeri:
            print(f"  {f}:{i}  {corta(r)}")
    if non_letti:
        print("non letti (non sono testo, aprili tu): " + ", ".join(non_letti))
    if nostre:
        print(f"NOSTRE MISURE, {len(nostre)} righe:")
        for f, i, r in nostre:
            print(f"  {f}:{i}  {corta(r)}")
        print("togli le sezioni intere, non le righe (i numeri stanno nelle righe intorno):")
        for f, dal, al, titolo in sezioni(d, nostre):
            print(f"  {f}: righe {dal}-{al}  «{titolo}»")
        sys.exit(f"fonti di {a.id} non pulite")
    print(f"fonti di {a.id}: nessuna nostra misura trovata")


def cmd_status(a):
    reg = Registry()
    killed = reg.killed()
    for e in (e for e in reg.entries() if e["kind"] == "idea"):
        d, stage = _dir(e["idea"]), "nata"
        for f, s in STAGES:
            if (d / f).exists():
                stage = s
        if e["idea"] in killed:
            stage = f"uccisa ({killed[e['idea']]['step']})"
        print(f"{e['idea']:32} {stage:18} {e.get('horizon') or '':9} {e.get('market') or '':5} {e.get('destination') or 'prop':5} {e['door']}")
    print(f"\nidee: {len(reg.ideas())} nate, {reg.ideas_measured()} misurate, {len(killed)} uccise")


def main():
    ap = argparse.ArgumentParser(prog="ricerca", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(required=True)
    p = sub.add_parser("fonti")
    p.add_argument("id")
    p.set_defaults(fn=cmd_fonti)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    p = sub.add_parser("pagina")
    p.add_argument("--port", type=int, default=8001)
    p.set_defaults(fn=lambda a: __import__("ricerca.pagina", fromlist=["serve"]).serve(a.port))
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
