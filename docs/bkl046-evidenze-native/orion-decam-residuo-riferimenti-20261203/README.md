# BKL-046 · Segnale differenza DECam e riferimenti indipendenti in Orion

Il confronto r collega le quattro esposizioni DECam, due SkyMapper e le esposizioni Pan-STARRS1 disponibili, usando gli stessi punti e indici di sottotessera. Si misura la differenza **RAW calibrato meno InstCal riportato alla scala spaziale del RAW**. Il codice verifica le mediane già archiviate, il supporto comune, le maschere e il taglio Gaia. La differenza riassume gli effetti complessivi tra i due prodotti.

| Confronto al centro | Con SkyMapper | Con Pan-STARRS1 |
| --- | ---: | ---: |
| RAW calibrato | +0,929–+0,964 | +0,738–+0,976 |
| InstCal riscalato | −0,976–−0,940 | −0,810–−0,381 |
| Differenza RAW meno InstCal | +0,964–+0,976 | +0,536–+0,881 |

Intervalli delle mediane Spearman per ciascuna delle tre notti Pan-STARRS1, sulle otto sottotessere appaiate disponibili per notte. La differenza riproduce nella regione centrale la componente concorde con entrambi i riferimenti. Tolto il piano, la correlazione con Pan-STARRS1 varia da −0,607 a +0,881 tra le notti. In periferia i confronti con la differenza non concordano fra i due strumenti. Il risultato riguarda soprattutto la componente centrale su grande scala. Resta aperto quale stadio della pipeline la generi o la sottragga. Nessuna prova nativa o chiusura scientifica.

## Riproduzione

`esporta-DECam.py` ricostruisce i campioni dai FITS dell'archivio coordinatore BKL‑046 su H:. `confronta.py` verifica il JSON di esportazione e unisce i riferimenti SkyMapper e Pan-STARRS1 archiviati. I due script usano Python 3.12 con Astropy 7.2.0 e NumPy 2.3.5. Le colonne conservano i valori del RAW calibrato, di InstCal originale, di InstCal riscalato e della loro differenza.

