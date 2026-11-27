# Monitor degli spread FundedNext

- **Cosa registra:** gli spread dal vivo di NDX100, SPX500 e GER30, presi dallo stesso flusso pubblico usato dalla pagina
  fundednext.com/symbols (WebSocket `wss://quote.fundednext.com`).
- **Formato:** un riga per minuto e simbolo, con numero di quotazioni, spread minimo, mediano, medio e massimo, ultimo bid e ask.
  Orari in UTC e ora di New York.
- **In locale:** `pip install websockets`, poi `python spread_monitor.py --minuti 60`.
- **H24 senza PC:** con GitHub Actions (`.github/workflows/spread.yml`). Un lavoro ogni 6 ore registra per circa 5 ore e
  50 minuti e salva i CSV in `dati/`. Le pause tra un lavoro e l'altro sono di pochi minuti. Sui repository pubblici è gratuito
  senza limiti; su quelli privati i minuti gratuiti (2.000 al mese) non bastano per coprire tutte le 24 ore.
- **Limiti:**
  - il flusso non è documentato da FundedNext e può cambiare;
  - va confrontato almeno una volta con lo spread mostrato nel terminale MT5 del conto vero.
