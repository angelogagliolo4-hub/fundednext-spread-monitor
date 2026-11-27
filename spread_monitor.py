"""Registra gli spread dal vivo di FundedNext (stesso flusso usato dalla pagina pubblica fundednext.com/symbols).

Fonte: WebSocket wss://quote.fundednext.com; messaggio d'iscrizione {"type":"quote","op":"subscribe","to":"NDX100,..."};
ogni messaggio contiene bid, ask e spread del simbolo. Il flusso non e' documentato: puo' cambiare senza preavviso, e non e'
garantito che coincida al decimo con lo spread del conto MT5 (va confrontato una volta con il terminale).

Per ogni minuto e simbolo salva: numero di quotazioni, spread minimo / mediano / medio / massimo, ultimo bid e ask.
Uso:  python spread_monitor.py --minuti 350 --simboli NDX100,SPX500,GER30 --cartella dati
Scrive in <cartella>/spread_AAAA-MM.csv (UTC e ora di New York), aggiungendo righe ai file esistenti.
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import json
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import websockets

URL = "wss://quote.fundednext.com"
NY = ZoneInfo("America/New_York")
CAMPI = ["minuto_utc", "minuto_new_york", "simbolo", "quotazioni", "spread_min", "spread_mediano", "spread_medio", "spread_max",
         "bid", "ask"]


def scrivi(cartella: Path, minuto: datetime, dati: dict) -> None:
    f = cartella / f"spread_{minuto:%Y-%m}.csv"
    nuovo = not f.exists()
    with f.open("a", newline="", encoding="utf-8") as h:
        w = csv.writer(h)
        if nuovo:
            w.writerow(CAMPI)
        for sym, v in sorted(dati.items()):
            s = v["spread"]
            w.writerow([minuto.strftime("%Y-%m-%d %H:%M"), minuto.astimezone(NY).strftime("%Y-%m-%d %H:%M"), sym, len(s),
                        round(min(s), 3), round(statistics.median(s), 3), round(statistics.fmean(s), 3), round(max(s), 3),
                        v["bid"], v["ask"]])


async def registra(simboli: list[str], fine: float, cartella: Path) -> None:
    minuto_corrente, dati = None, {}
    tentativi = 0
    while time.time() < fine:
        try:
            async with websockets.connect(URL, additional_headers={"Origin": "https://fundednext.com"},
                                          ping_interval=20, open_timeout=20) as ws:
                await ws.send(json.dumps({"type": "quote", "op": "subscribe", "to": ",".join(simboli)}))
                tentativi = 0
                while time.time() < fine:
                    try:
                        msg = await asyncio.wait_for(ws.recv(), timeout=30)
                    except asyncio.TimeoutError:
                        msg = None                         # mercato fermo: nessuna quotazione
                    ora = datetime.now(timezone.utc).replace(second=0, microsecond=0)
                    if minuto_corrente is not None and ora != minuto_corrente and dati:
                        scrivi(cartella, minuto_corrente, dati)
                        dati = {}
                    minuto_corrente = ora
                    if msg is None:
                        continue
                    d = json.loads(msg).get("data") or {}
                    v = d.get("v") or {}
                    if d.get("n") in simboli and v.get("ask") and v.get("bid"):
                        x = dati.setdefault(d["n"], {"spread": []})
                        x["spread"].append(float(v["ask"]) - float(v["bid"]))
                        x["bid"], x["ask"] = v["bid"], v["ask"]
        except Exception as e:                             # connessione persa: si riprova con attese crescenti
            tentativi += 1
            attesa = min(5 * 2 ** tentativi, 120)
            print(f"{datetime.now(timezone.utc):%H:%M:%S} connessione persa ({e!r}), riprovo tra {attesa} s", flush=True)
            await asyncio.sleep(attesa)
    if dati and minuto_corrente is not None:
        scrivi(cartella, minuto_corrente, dati)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--minuti", type=float, default=60, help="durata della registrazione")
    ap.add_argument("--simboli", default="NDX100,SPX500,GER30")
    ap.add_argument("--cartella", default="dati")
    a = ap.parse_args()
    cartella = Path(a.cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    asyncio.run(registra([s.strip() for s in a.simboli.split(",")], time.time() + a.minuti * 60, cartella))


if __name__ == "__main__":
    main()
