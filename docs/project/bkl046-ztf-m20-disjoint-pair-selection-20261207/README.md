# BKL-046 — Coppia ZTF M20 senza esposizioni già impiegate

La ricerca riguarda campo ZTF 282, banda r, CCD08 Q1, nell’intervallo JD 2458250–2458400. L’archivio ha restituito 377 esposizioni. Prima di leggere i log sono state escluse tutte le date già usate per il confronto precedente, 19 e 22 giugno e 8 e 9 luglio. Da ciascuna notte rimanente si selezionano al massimo tre esposizioni da 30 s con infobits=0 e vicine alla geometria e alla qualità d’immagine prefissate. I criteri esatti sono in `protocollo.json`.

I sette log selezionati coprono cinque notti. Otto coppie passano il controllo di data, massa d’aria, seeing e contrasto. Il criterio prefissato sceglie quella con il contrasto maggiore.

| Ruolo | Identificativo | Data UTC | Fondo mediano del log |
| --- | --- | --- | ---: |
| Fondo alto | 20180731263356 | 31 luglio 2018 | 1.095,50 DN |
| Controllo | 20180519439363 | 19 maggio 2018 | 197,40 DN |

Differenza di fondo 898,10 DN, di massa d’aria 0,102 e di seeing 0,155″, su 73 giorni. La scelta è basata sulle mediane dei log calibrati. È indipendente per identità di posa rispetto al confronto del 22 giugno, ma il contrasto elevato è un criterio di selezione. La verifica del rumore nei grezzi, delle maschere DQ e della trasferibilità del risultato usa un passaggio separato.

Sono state riprodotte due volte le selezioni dai log, con rapporto identico. Nei JSON sono registrati gli URL dei log e gli SHA-256 dei byte riletti. Nessuna esecuzione PixInsight o chiusura scientifica.

- [IRSA — Metadati ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html)
