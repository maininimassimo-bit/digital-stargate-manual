# BKL-046 — Unità di provenienza per la conferma delle decisioni IA

I rapporti astrometrici v149 e v150 contengono le righe di verifica di due visite LMC, con due stimatori applicati alle medesime righe. Il replay conta ogni terna esposizione–SCI–sorgente una volta, verifica le chiavi dei due stimatori e confronta le partizioni. Le componenti di provenienza collegano transivamente esposizione, visita e ID Gaia. Le componenti indicano legami osservati. La loro separazione, da sola, non prova indipendenza statistica. [v149](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/bdb8c6b55fccd000d2e1d34560df9964093ec7a6) · [v150](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/d68332b1ac46d7827fb518d63c9d651ca81c3ce5)

| Visita | Occorrenze | ID Gaia distinti | ID in entrambi i lati della partizione per esposizione |
| --- | ---: | ---: | ---: |
| GO-11444 | 992 | 440 | 206 |
| GO-17905 | 227 | 213 | 4 |

Nel totale ci sono 1.219 occorrenze e 557 sorgenti distinte. Le 96 sorgenti in comune tra visite fanno confluire le nove esposizioni in un'unica componente con il criterio dichiarato. Una sorgente compare fino a sette volte. Le due visite non possono essere assegnate a partizioni indipendenti senza trattare esplicitamente questi legami. I dati sono già stati esaminati e forniscono zero unità confermative.

Il calcolo illustrativo riusa l'errore unilaterale 1/1.400 del disegno a quota fissa. Con zero esiti avversi ipotetici e indipendenza assunta, il limite superiore sarebbe 0,593% contando le 1.219 occorrenze e 1,292% contando i 557 ID. Cambia quindi la decisione illustrativa alla soglia dell'1%. Anche l'indipendenza dei 557 ID resta da dimostrare. Nessuno dei due valori è una stima del rischio di un modello.

Il verificatore rifiuta occorrenze duplicate, provenienza assente e assegnazioni contraddittorie della stessa esposizione. Dimostra su fixture il collegamento transitivo e la conservazione di unità disgiunte. Nessuna interrogazione di provider. Il prossimo disegno deve fissare prima delle assegnazioni le unità, le dipendenze di acquisizione e le regole per separare le etichette dai valutatori.
