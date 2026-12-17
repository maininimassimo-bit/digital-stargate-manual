# BKL-046 · NGC 1850, tre visite MUSE aggiuntive per la coppia 617/61

Il protocollo ha selezionato un prodotto MUSE per ciascuna delle dieci date UTC ancora inesplorate nell’indice ESO già archiviato. Per le date con più prodotti ha scelto quello con esposizione maggiore. Tutti i dieci ritagli di continuo hanno superato la stessa registrazione Gaia e gli stessi criteri di v686. La sorgente 617 è coperta e associata in nove visite, la sorgente 61 in tre. Le tre visite comuni e la visita di riferimento del 6 febbraio 2021 hanno finestre osservative disgiunte. [Servizio SODA dell’archivio ESO](https://www.eso.org/cms/eso-data/programmatic-access.html)

Per ciascuna visita comune sono stati acquisiti due ritagli spettrali. I cinque modelli originali sono ammissibili per entrambe le stelle. La tabella usa il colore diretto F673N/F502N della 617 diviso per lo stesso colore della 61. La variazione temporale usa lo stesso modello nelle due visite. Per le misure HST sono mantenuti tutti gli scenari fissati in v693.

| Visita UTC | Doppio rapporto MUSE | Variazione rispetto al 6 febbraio 2021 | HST/MUSE − 1 |
| --- | ---: | ---: | ---: |
| 7 dicembre 2020 | 1,0982–1,1854 | −7,07% … −2,26% | −3,90% … +4,08% |
| 18 dicembre 2020 | 1,1284–1,3395 | −4,52% … +12,46% | −14,96% … +1,29% |
| 20 dicembre 2020 | 1,1927–1,3905 | +0,93% … +16,74% | −18,08% … −4,17% |
| 6 febbraio 2021 | 1,1709–1,2127 | riferimento | −6,07% … −2,38% |

Il 7 dicembre il rapporto è più basso e il 20 dicembre è più alto del riferimento in tutti i cinque modelli appaiati. Il segno del confronto HST–MUSE dipende dal modello il 7 e il 18 dicembre. Questi intervalli descrivono la sensibilità a epoca e modello. Non stimano la variabilità intrinseca e non separano calibrazione di visita, PSF e contaminazione. Le visite disgiunte possono contribuire al medesimo cubo combinato o all’estrazione degli autori. Il FITS pubblicato della sorgente 617 resta indisponibile agli indirizzi verificati. Il CDS segnala un degrado dei servizi di Strasburgo. [Avviso CDS](https://cds.unistra.fr/) · [Dati e metodo di Kamann et al.](https://academic.oup.com/mnras/article/518/1/1505/6795941)

I sedici FITS sono custoditi su H con impronte nei due manifest di acquisizione. Gli script di analisi ricevono la radice dell’archivio, questa directory e le directory dei pacchetti Astropy e SciPy, in quest’ordine. Le analisi sono state ripetute con un thread OpenBLAS. Nessuna prova PixInsight è stata avviata. L’asse scientifico resta aperto.