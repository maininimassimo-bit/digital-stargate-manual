# BKL-046 MARS · DQ dell’anello di fondo nella fotometria Gaia XP

La verifica ha ricostruito 1.132 misure di apertura su 566 stelle, usando i centri e gli stessi FITS della fotometria archiviata. Ha riprodotto i residui Gaia XP sulla scala originale, stimata sull'altra metà dei settori. Nelle aperture stellari sono rimasti ammessi i bit ZTF 1 e 11. Il confronto ha cambiato soltanto l'anello di fondo da 8 a 12 pixel, richiedendo DQ zero e pixel finiti per stimarne la mediana. [Guida pixel mask ZTF, sezione 10.3](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_explanatory_supplement.pdf#page=78)

| Campo, supporto DQ zero almeno 75% | Stelle conservate | P90 della variazione assoluta di flusso a 7 px | P90 residuo XP prima → dopo sulle stesse stelle |
| --- | ---: | ---: | ---: |
| Orion | 224 su 255 | 0,198% | 1,79% → 1,84% |
| M20 | 307 su 311 | 1,839% | 9,98% → 9,97% |

Il cambio del fondo ha prodotto variazioni individuali fino all'1,51% in Orion e al 7,12% in M20. Il residuo aggregato all'XP è rimasto comparabile in questa prova. Il rapporto conserva anche i risultati con soglie del 50% e 90% e la numerosità per settore.

La proposta per revisione fissa separatamente la maschera delle aperture e quella dell'anello. Per il confronto nativo richiede gli stessi identificativi stellari, lo stesso supporto di pixel tra la copia di riferimento e la copia trattata, e la scala originale. Il 75% è la quota di supporto candidata per la revisione, già usata nel confronto di partenza. La seconda esecuzione ha riprodotto il rapporto byte per byte. Nessuna tolleranza scientifica approvata, nuova esecuzione PixInsight o richiesta R4.
