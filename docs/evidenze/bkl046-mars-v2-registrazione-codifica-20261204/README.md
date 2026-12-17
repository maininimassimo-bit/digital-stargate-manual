# BKL-046 MARS V2 — Registrazione sui FITS codificati

Il collaudo ha usato i due FITS candidati V2 prima di SPFC e le maschere DQ originali, verificati per SHA-256. Ha ricostruito la scala DN dalla testata FITS e ricalcolato i 20 casi di traslazione, fondo e guadagno per campo sulle sorgenti già selezionate. Il supporto richiede un intorno 5 × 5 interamente valido per ogni campione del modello di registrazione.

| Campo | Sorgenti con almeno 300 campioni, FITS precedente | Sorgenti con almeno 300 campioni, FITS V2 | P95 peggiore della traslazione | P95 peggiore del guadagno |
| --- | ---: | ---: | ---: | ---: |
| Orion | 156/255 | 255/255 | 0,00537 px | 0,138 punti percentuali |
| M20 | 281/311 | 311/311 | 0,00777 px | 0,318 punti percentuali |

Rispetto al collaudo sui pixel grezzi, la variazione massima del P95 è inferiore a 1,6 × 10⁻⁹ px per la traslazione e a 7,4 × 10⁻⁸ punti percentuali per il guadagno. Il controllo ha respinto l'azzeramento di un pixel di una sorgente ammessa in entrambi i campi. Le due esecuzioni hanno prodotto lo stesso JSON.

Il risultato verifica la conservazione del supporto e la sensibilità del metodo dopo la codifica **prima di SPFC**. La risposta di SPFC e MARS, l'interpretazione del fondo e le tolleranze native restano da qualificare. Nessuna prova nativa, richiesta R4 o chiusura scientifica in questo controllo.
