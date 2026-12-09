# BKL-046 — confronto della PSF nominale su supporto identico

Protocollo sigillato prima del calcolo (SHA-256 774ee0f5c829839604854bf29347a98a355d527cc54534de805af5ef580c36dc). Si confrontano i valori VPHAS+ originali con quelli filtrati a FWHM nominale 2″ e 3″. Per tutti e tre i bracci si usa l'intersezione esatta dei punti eleggibili. A soglia 90 restano 9.203 punti, aggregati in 160 celle con la stessa tripla di CCD. In ogni confronto sono identici anche i dati di stima e verifica, con divisione per quadranti e fascia di esclusione di due pixel SHASSA. [Supporto dei filtri](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/90354aec1ee8dee1eb8207b27e1a3a7c9848eac5) · [Confronto precedente senza imporre supporto comune](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/d311fc14383bd5867fd0df97feeb9aca7c934892)

| Braccio, soglia 90 e fascia 2 | Controlli migliorati aggiungendo i a piano+r | Controlli migliorati aggiungendo SHASSA a piano+r+i | Riduzione mediana RMSE per SHASSA |
| --- | ---: | ---: | ---: |
| Originale | 2/3 | 2/3 | 25,1% |
| FWHM 2″ | 3/3 | 3/3 | 22,6% |
| FWHM 3″ | 3/3 | 3/3 | 42,1% |

Senza fascia, in tutti e tre i bracci SHASSA migliora tre dei quattro controlli valutabili. A soglia 100 restano 306 punti comuni e nessuna cella supera i requisiti aggregati. Il confronto isola la sensibilità al filtro nominale sui punti rimasti. Tre controlli non stabiliscono un'ottimizzazione generale della PSF. Il segnale in r, i profili effettivi e la calibrazione assoluta restano da qualificare. Due replay identici byte per byte, zero avvii PixInsight e zero chiusure scientifiche.