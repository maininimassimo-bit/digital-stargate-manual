# DECam S12 — verifica delle incertezze previste dalle mappe di peso

BKL-046, asse NOISE_FLUX/1. Sulle sei visite InstCal r-band dei tre programmi fissati in v518, si confrontano le somme in aperture a basso contrasto con la previsione delle mappe di varianza inversa v554. Si mantengono le regioni, le dimensioni, le soglie e la divisione spaziale di v553, aggiungendo il requisito di peso finito e positivo a DQ 0.

La previsione diagonale parte da `1 / peso` per pixel. Viene propagata attraverso la sottrazione del fit lineare del fondo includendo la covarianza fra la somma nell’apertura e il piano stimato dai medesimi pixel. La propagazione è condizionata alla maschera dell’ultimo fit e assume una covarianza iniziale diagonale. Un controllo con una matrice di proiezione esplicita e varianze eterogenee verifica il calcolo a tolleranza relativa 10⁻¹².

| Lato in pixel | Dispersione osservata / prevista nelle file dispari | Calibrazione sulle file pari della stessa visita | Calibrazione dagli altri due programmi |
| ---: | ---: | ---: | ---: |
| 4 | 1,235–1,324× | 0,972–0,995, 6/6 entro ±10% | 0,943–1,045, 6/6 |
| 8 | 1,428–1,593× | 0,965–0,992, 6/6 entro ±10% | 0,911–1,072, 6/6 |
| 16 | 1,792–2,091× | 0,957–0,999, 6/6 entro ±10% | 0,882–1,111, 4/6 |

Nessuna visita rientra in ±10% dalla previsione diagonale senza calibrazione empirica. A lato 16, la sottrazione del piano riduce il sigma teorico di circa il 9,4%. Nelle file dispari la frazione di aperture entro ±1 sigma è 37,1–41,6% per la mappa propagata e 63,5–65,8% dopo la calibrazione sulla stessa visita.

Il confronto fra programmi mostra che un unico fattore empirico non soddisfa la soglia per tutte le visite a lato 16. Le aperture sono selezionate sui residui della stessa esposizione, che possono includere sorgenti deboli. I risultati misurano il fondo selezionato e la trasferibilità della sua dispersione entro questo campione. Restano da verificare la copertura degli intervalli per fonti misurate e la propagazione dopo ricampionamento.

Due esecuzioni hanno prodotto lo stesso JSON. SHA-256 di `riscontro.json` `cc213d66c43a85ae907e6f2cbf451f220a959e3e5492220dda8fdac0b1ac12e3`.
