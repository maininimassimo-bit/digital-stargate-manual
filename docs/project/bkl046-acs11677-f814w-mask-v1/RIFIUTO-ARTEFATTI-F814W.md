# BKL-046 · Verifica del rifiuto di picchi compatti F814W

La coorte è stata congelata prima di leggere le maschere da valutare. Sono stati selezionati picchi isolati sui quattro FLC da 10 s di GO‑11677. La selezione usa il rapporto segnale-rumore del centro, la caduta di intensità nei pixel adiacenti e l'assenza di un picco comparabile nella stessa posizione celeste in almeno altre due visite. Durante questa selezione il bit DQ 4096 è ignorato in memoria. Gli altri bit restano applicati e le maschere ricalcolate non sono lette.

| Segnale del picco sopra il fondo, in elettroni | Selezionati | Respinti dal DQ d'archivio | Respinti dalla nuova maschera |
| --- | ---: | ---: | ---: |
| 45–120 | 94 | 94 | 94 |
| 120–350 | 94 | 94 | 94 |
| 350–4.000 | 768 | 768 | 768 |
| Totale | 956 | 956 | 956 |

Entrambe le procedure hanno respinto il pixel centrale di tutti i picchi selezionati. Il confronto è appaiato e conserva ogni posizione. La selezione è indipendente dalle etichette delle maschere, ma usa le stesse esposizioni F814W dello studio di recupero. Non stabilisce l'origine fisica di ogni evento e non stima la sensibilità su artefatti estesi o deboli, sui pixel adiacenti o su campi non osservati. La quota per fascia e chip è un limite di campionamento, non una stima della distribuzione naturale degli eventi.

Entrambe le fasi sono state rieseguite e hanno prodotto file identici. L'esito documenta la reiezione nel dominio testato, senza chiusure scientifiche.

[STScI, raggi cosmici e pixel caldi nel sensore ACS](https://hst-docs.stsci.edu/acsdhb/chapter-4-acs-data-processing-considerations/4-3-dark-current-hot-pixels-and-cosmic-rays)
