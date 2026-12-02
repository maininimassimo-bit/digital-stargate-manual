# BKL-046 — Sensibilità dei rapporti Gaia–STIS alla risoluzione

Il controllo v661 rilegge le nove sorgenti e i 36 rapporti di v660. Per ogni finestra applica a STIS una gaussiana locale con FWHM pari alla lunghezza d'onda centrale divisa per il potere risolutivo. I tre profili usano rispettivamente R BP/RP pari a 30/35, 45/50 e 60/70. Sono valori esplorativi fissati prima dell'esecuzione. La calibrazione Gaia descrive una risoluzione variabile con lunghezza d'onda e strumento. [De Angeli et al.](https://doi.org/10.1051/0004-6361/202243680) · [Montegriffo et al.](https://doi.org/10.1051/0004-6361/202243880)

| Rapporto (nm) | Finestra | Scarto assoluto mediano con STIS nativo | Intervallo delle mediane con i tre profili |
| --- | ---: | ---: | ---: |
| 500,7 / 656,3 | 3 nm | 2,62% | 1,44–1,88% |
| 500,7 / 656,3 | 9 nm | 1,74% | 1,95–2,11% |
| 672,4 / 656,3 | 3 nm | 3,84% | 0,62–1,62% |
| 672,4 / 656,3 | 9 nm | 0,33% | 0,73–1,39% |

Sul rapporto 500,7/656,3 a 3 nm, il massimo assoluto dell'intera coorte passa dal 43,47% con STIS nativo a 7,98–17,62% con i tre profili. Ogni profilo migliora lo scarto assoluto per sette o otto sorgenti su nove. A 9 nm tutte le mediane riportate aumentano dopo la convoluzione. Il rapporto 672,4/656,3 a 3 nm mostra anche il caso in cui la mediana migliora e il massimo aumenta con il profilo più largo. Il riscontro conserva tutte le sorgenti, profili e code della distribuzione.

Il replay dei 36 rapporti precedenti ha uno scarto assoluto massimo di 2,23 × 10⁻¹⁶. Le 162 integrazioni a due ordini di quadratura differiscono al massimo di 1,34 × 10⁻¹⁵ in relativo. Due esecuzioni hanno prodotto lo stesso JSON. Il calcolo usa il flusso Gaia già verificato in v660, ricostruito dal rapporto con il riferimento STIS ancorato. Le gaussiane sono approssimazioni. La risposta effettiva per sorgente, le differenze di epoca, le curve dei filtri reali e l'indipendenza della calibrazione restano aperte.