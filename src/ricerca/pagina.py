"""La pagina del desk di ricerca: le idee e il loro registro, in sola lettura.

    ricerca pagina [--port 8001]
    PYTHONPATH=src python3 -m ricerca.pagina [--port 8001]     # senza poetry: solo libreria standard

Ascolta solo su 127.0.0.1. Legge registro/trials.jsonl (o RICERCA_REGISTRO) e idee/<id>/:
non scrive niente, quindi non conta come uno sguardo.
"""
from __future__ import annotations

import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

QUI = Path(__file__).resolve().parent
RADICE = QUI.parents[1]                                      # research-engine/
REGISTRO = Path(os.getenv("RICERCA_REGISTRO") or RADICE / "registro" / "trials.jsonl")
IDEE = RADICE / "idee"
PAGINA = QUI / "pagina.html"


def righe_registro() -> list[dict]:
    if not REGISTRO.exists():
        return []
    rows = []
    for line in REGISTRO.read_text().splitlines():
        if not line.strip():
            continue
        e = json.loads(line)
        m = e.get("metrics") or {}
        rows.append({"seq": e["seq"], "ts": e["ts"][:16].replace("T", " "), "kind": e["kind"],
                     "idea": e.get("idea") or (e.get("spec") or {}).get("id") or "",
                     "door": e.get("door"), "horizon": e.get("horizon"), "market": e.get("market"),
                     "step": e.get("step"), "eccesso_pp": m.get("eccesso_pp"),
                     "errori_standard": m.get("errori_standard"),
                     "text": e.get("reason") or e.get("title") or e.get("text")})
    return rows


def registro() -> dict:
    rows = righe_registro()
    return {"ideas": sum(r["kind"] == "idea" for r in rows),
            "measured": len({r["idea"] for r in rows if r["kind"] == "measure"}),
            "killed": sum(r["kind"] == "killed" for r in rows), "rows": rows}


def idee() -> dict:
    out = []
    for d in sorted(p for p in IDEE.iterdir() if p.is_dir()) if IDEE.exists() else []:
        stage = "nata"
        for f, s in (("hypothesis.md", "ipotesi"), ("critique.md", "critica"), ("misura.json", "misurata"),
                     ("dossier.md", "dossier"), ("KILLED", "uccisa")):
            if (d / f).exists():
                stage = s
        critique = (d / "critique.md").read_text() if (d / "critique.md").exists() else ""
        misura = json.loads((d / "misura.json").read_text()) if (d / "misura.json").exists() else {}
        out.append({"id": d.name, "stage": stage,
                    "critic": "KILL" if "VERDETTO: KILL" in critique else "GO" if "VERDETTO: GO" in critique else None,
                    "eccesso_pp": misura.get("eccesso_pp"), "errori_standard": misura.get("errori_standard")})
    return {"ideas": out}


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            self._send(200, "text/html; charset=utf-8", PAGINA.read_bytes())
        elif path == "/api/registry":
            self._send(200, "application/json", json.dumps(registro()).encode())
        elif path == "/api/staging":
            self._send(200, "application/json", json.dumps(idee()).encode())
        else:
            self._send(404, "text/plain; charset=utf-8", b"non trovato")

    def _send(self, code: int, ctype: str, body: bytes):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def serve(port: int = 8001) -> None:
    srv = ThreadingHTTPServer(("127.0.0.1", port), _Handler)
    print(f"pagina del desk di ricerca: http://127.0.0.1:{port}  (Ctrl+C per fermarla)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    ap = argparse.ArgumentParser(prog="ricerca.pagina")
    ap.add_argument("--port", type=int, default=8001)
    serve(ap.parse_args().port)
