# BKL-046 · Ricorrenza dei picchi secondari fra visite GO-9433

La prova ricalcola la curva delle soglie sulle 441 osservazioni e conserva la posizione di ogni picco nella griglia celeste della prima visita e rispetto al nucleo sul rivelatore. La verifica ha confermato che le nuove coordinate lasciano invariati la selezione, il dettaglio dei picchi e i conteggi della curva precedente. Il confronto usa un raggio di un pixel, lo stesso del controllo originale. Il vicino catalogato selezionato al 2% ricompare nella posizione attesa fra visite.

| Soglia esplorativa | Primarie con picchi senza associazione distinta | Primarie con una coppia sul cielo fra visite | Primarie con una coppia fra visite solo in coordinate del rivelatore |
|---:|---:|---:|---:|
| 1,5% | 6 | 3 | 0 |
| 1,0% | 13 | 5 | 0 |
| 0,5% | 17 | 8 | 0 |

All'1% i cinque casi ricorrenti hanno ordinali 621, 957, 1011, 1472 e 1563. Le distanze minime in griglia celeste fra visite vanno da 0,171 a 0,371 pixel. Ruotando le seconde posizioni attorno alla rispettiva primaria di undici angoli fissi fra 30 e 330 gradi, nessun nucleo produce un'associazione entro un pixel. Le rotazioni riusano le stesse sorgenti e sono un controllo geometrico descrittivo.

Queste posizioni prioritarie possono essere confrontate direttamente con immagini indipendenti. La ricorrenza sul cielo è compatibile sia con una sorgente reale sia con una struttura celeste ripetibile, come le ali della primaria o una sovrapposizione. La classificazione astrofisica dei picchi e il tasso generale di falsi sdoppiamenti restano aperti. Il protocollo congelato resta al 2%. Nessuna prova nativa PixInsight.

Due esecuzioni hanno prodotto gli stessi byte. SHA-256 del rapporto 8F6BC14CE9415CC5989607AA2163752AC45B461F9BC24D6E29D7042575DEE615.
