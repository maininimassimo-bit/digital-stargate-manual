# BKL-046 — Verifica della sensibilità alla registrazione su angoli intermedi

Il banco riproduce integralmente i risultati precedenti nelle otto direzioni. Aggiunge 24 direzioni a passo di 11,25 gradi e gli spostamenti di 0,015, 0,035 e 0,075 pixel. Usa le stesse pose ZTF, le stesse stelle selezionate e lo stesso stimatore appaiato. L'iniezione mantiene interpolazione bilineare, unione dei flag DQ, guadagno del 2% e fondo additivo di 25 DN. Il supporto comune per ogni ampiezza non nulla rimane di 199 stelle in Orion e 300 in M20.

| Campo e apertura | Ampiezza | Inviluppo precedente, pp | P90 massimo sulla griglia estesa, pp |
| --- | ---: | ---: | ---: |
| Orion 7 px | 0,010 px | 0,030084 | 0,030152 |
| Orion 7 px | 0,050 px | 0,089601 | 0,094252 |
| Orion 7 px | 0,100 px | 0,147331 | 0,160525 |
| M20 3 px | 0,025 px | 0,393436 | 0,414811 |
| M20 3 px | 0,100 px | 1,593693 | 1,627702 |
| M20 7 px | 0,100 px | 0,582638 | 0,597952 |

Il confronto prende il maggiore tra il P90 sul supporto della direzione e quello sul supporto comune. I tre spostamenti intermedi rimangono entro il limite della prima ampiezza storica superiore per entrambi i campi e le due aperture. Ai livelli storici l'inviluppo viene invece superato in 12 combinazioni di campo, ampiezza e apertura. In Orion a 7 pixel e 0,100 pixel otto direzioni superano il valore precedente. In Orion a 3 pixel il massimo storico copre tutte le direzioni aggiunte.

Il risultato identifica i limiti dell'inviluppo di otto direzioni. I valori estesi restano sensitività empiriche del banco. Non costituiscono soglie di accettazione o un limite dimostrato per tutti gli angoli e tutte le scene. Zero prove native e zero chiusure scientifiche. Il piano nativo e il valutatore candidato restano alla versione revisionata corrente.

Per riprodurre da DSG-Shared, eseguire misura.py con Python 3.12 e il percorso di uscita. Lo script legge il sorgente e il rapporto originari su H: e controlla i relativi SHA-256 prima del replay. Il rapporto conserva i P90 per direzione, le aperture e i conteggi del supporto.


Due esecuzioni hanno prodotto gli stessi byte.
