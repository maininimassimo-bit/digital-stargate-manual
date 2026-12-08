# M8 · Contrasti NB659 senza riuso dei riquadri MUSE

Il controllo usa i 396 riquadri MUSE/VPHAS+ del rapporto sul punto zero. Elimina il riuso dello stesso riquadro fra coppie all'interno di un puntamento. Le coppie distano 7,5–12,5″ e rientrano nel quartile di contrasto nominale più alto. Le selezioni usano solo posizione e contrasto previsto. La verifica a blocchi sceglie una coppia per cella e ripete l'analisi su 27 combinazioni di lato e traslazione della griglia per puntamento.

| Puntamento MUSE | Coppie condivise → disgiunte | Rapporto mediano osservato/previsto | Intervallo delle mediane nelle griglie con almeno 5 coppie |
| --- | ---: | ---: | ---: |
| ADP.2023-08-30T11:07:04.738 | 194 → 42 | 0,928 | 0,516–1,299 |
| ADP.2023-08-31T15:47:56.161 | 126 → 21 | 1,856 | 1,221–1,856 |
| ADP.2023-09-01T12:56:41.557 | 219 → 36 | 0,101 | −0,212–0,493 |

Usando le stesse coppie disgiunte, la variazione di traslazione del filtro, coda dello spettro e magnitudine Vega sposta le mediane rispettivamente negli intervalli 0,910–1,045, 1,819–2,099 e 0,099–0,112. Il terzo puntamento ha lo stesso segno nel 52,8% delle coppie nominali. In ciascun puntamento 25 griglie superano la soglia descrittiva e due hanno quattro coppie, tutte conservate nel rapporto.

La differenza di scala tra il secondo e il terzo puntamento persiste senza riutilizzare i riquadri. Gli intervalli descrivono le configurazioni applicate agli stessi dati. Le dipendenze spaziali, la PSF, il fondo, la risposta locale e le epoche di acquisizione restano rilevanti. La calibrazione assoluta del diffuso resta aperta.

Il banco riproduce prima i conteggi delle coppie e le mediane del rapporto di partenza. Usare Python 3.12 con contrasti.py, il rapporto di partenza e un nuovo percorso di uscita. Due esecuzioni hanno prodotto byte identici. [Rapporto di partenza](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/77c069f932ceaa6fd64c4961feee51a729c5cade/docs/project/bkl046-m8-muse-vphas-zero-point-20261208/riscontro.json)
