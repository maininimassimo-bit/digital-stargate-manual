# BKL-046 · Recupero della carica in F814W su quattro visite ACS/WFC

La verifica confronta FLC pubblici del programma GO‑11677 nel campo di 47 Tuc. Le visite 06, 12, 18 e 24 risultano archiviate presso STScI. Da ciascuna visita sono state selezionate una posa da 100 s e la posa normale più corta sopra 1.000 s. La selezione geometrica ha scelto tre triplette con tre visite distinte per tripletta. La minima copertura bidirezionale tra coppie è 447/578 punti (77,34%) in ciascuna tripletta scelta.

Con gli ancoraggi Gaia del protocollo base, nessuno dei sei chip delle pose lunghe delle triplette ha raggiunto il minimo di 24 stelle di training e 16 di verifica. Una prova diagnostica ha usato stelle più deboli, G tra 18,5 e 21,5, soltanto sulle pose lunghe. Tutti e sei i chip lunghi hanno superato i criteri invariati, con P90 tra 0,405 e 0,475 pixel. Tre dei sei chip delle pose da 100 s hanno superato i criteri del protocollo base, mantenuto per tali pose.

| Esito sui 1.638 candidati rilevati nelle pose lunghe qualificate | Conteggio |
| --- | ---: |
| Due riferimenti brevi registrati non disponibili per quel centro | 1.011 |
| Scia oltre l'inviluppo consentito | 297 |
| Centro non verificato in almeno una posa breve | 216 |
| Altra componente satura nell'apertura | 113 |
| Più componenti di saturazione al centro | 1 |
| Misure fotometriche ammissibili | 0 |

Il conto dei candidati riguarda coppie sorgente–posa lunga, con possibili ripetizioni della stessa stella. Il mancato riscontro del centro nella posa breve non attribuisce la causa alla sola saturazione. Per la prossima prova sono disponibili anche quattro esposizioni F814W da 10 s in altre visite del programma. Andrà verificata la sovrapposizione con le pose lunghe già registrate e distinta la saturazione dalla mancanza di segnale o dallo scarto astrometrico.

I risultati riguardano l'ammissibilità del recupero, con soglia astrometrica P90 di 0,75 pixel, apertura di 12 pixel e supporto comune minimo del 97%. PixInsight è rimasto chiuso. Il test non dimostra il recupero della carica.

[Stato delle visite STScI](https://www.stsci.edu/hst-program-info/visits/?program=11677) · [Descrizione osservativa di Kalirai et al.](https://arxiv.org/html/1112.1426)
