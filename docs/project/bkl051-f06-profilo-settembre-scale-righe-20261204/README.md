# BKL-051 F06 · Scale spaziali del profilo nei dark di settembre

Il calcolo rilegge gli originali e riproduce esattamente proiezioni e ranghi della precedente verifica con gruppo riservato. Esclude 64 righe per bordo prima della decomposizione coseno discreta ortonormale. I periodi descrivono scale nel profilo per riga. I quattro gruppi restano separati e il profilo di riferimento per ciascuno usa solo gli altri tre. [Verifica con gruppi riservati](../bkl051-f06-profilo-settembre-gruppo-riservato-20261204/README.md)

| Periodo spaziale | Rango della prima posa nel gruppo Blu | Green | L-Pro | Red |
| --- | ---: | ---: | ---: | ---: |
| Da 2 a meno di 16 righe | 3 | 4 | 1 | 3 |
| Da 16 a meno di 64 righe | 1 | 3 | 3 | 4 |
| Da 64 a meno di 256 righe | 4 | 2 | 5 | 2 |
| Almeno 256 righe | 1 | 2 | 1 | 1 |

La banda da almeno 256 righe riproduce tutti e quattro i ranghi della misura senza scomposizione. Nelle tre bande più fini la prima posa è in testa al massimo in un gruppo. La banda più larga raccoglie dal 24,6 al 76,1% dell'energia del profilo della prima posa, a seconda del gruppo.

Un secondo controllo divide le righe in blocchi da 16, 32, 64 o 128. Per ciascuna larghezza esamina tutte le origini intere possibili. Le sole medie dei blocchi conservano tre primi posti per tutte le 240 combinazioni di larghezza e origine. Nei residui, con blocchi da 64, 55 origini su 64 danno zero primi posti e nove ne danno uno. La ricorrenza si concentra quindi nelle variazioni ampie del profilo, con poca dipendenza dall'origine dei blocchi.

Due esecuzioni hanno prodotto lo stesso rapporto su K. Il verificatore accetta i percorsi dei pacchetti Astropy/NumPy e SciPy e un nuovo output JSON. Il risultato è descrittivo e lascia aperta la separazione fra ordine, pausa e durata, da misurare con acquisizioni controllate. Zero avvii di PixInsight e zero chiusure scientifiche.
