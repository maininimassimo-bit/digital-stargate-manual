# BKL-051 F06, verifica dell'orientamento sui pixel XISF di M51

Sono stati riletti i dieci XISF congelati e ne sono state verificate le impronte. Il driver ha ricalcolato le statistiche con i moduli JavaScript fissati per il piano, dopo aver trasformato i pixel in memoria. Il comparatore Python fissato per il piano ha accettato tutte e cinque le coppie originali e respinto tutte e venti le alterazioni.

Per ogni coppia, la riflessione orizzontale o verticale altera le medie di 6 delle 9 regioni e la doppia riflessione ne altera 8. In tutti e tre i casi le medie a pieno fotogramma restano compatibili. Lo scambio dei due flat altera tutte e 10 le medie regionali aggregate per tre assi, includendo il fotogramma intero. I conteggi per regione indicano che almeno una delle tre medie oltrepassa la tolleranza fissata.

Per riprodurre, passare a esegui.cjs la directory del materiale M51 e il rapporto dell'oracolo intero. Passare a confronta.py il rapporto dell'oracolo, il JSON prodotto da Node e lo stage F06 fissato. I risultati grezzi ricalcolati hanno SHA-256 BC0871F758E31AB8C258E4D929CB1D7BEA24BD81F7EAD1B6769EEA53DADBA507. Il rapporto del comparatore ha SHA-256 0E838EEF7E37B3B7AB197C3F01DF91E28189E03C7235150696D5D37C91F17D82.

I risultati verificano il comportamento del comparatore offline. La mappatura dei pixel del lettore PixInsight e l'accettazione scientifica richiedono ancora la prova nativa con ammissione R4.
