# BKL-046 · DeMCELS SMP31 · Riscontro dei controlli luminosi a PSF comune

Sei pose da 30 s sono state confrontate con la stessa posa da 590,7106 s
(c4d_190108_080340) per ciascuna delle due stelle classificate NON_VARIABLE
in Gaia DR4. Si recentrano i ritagli sui centroidi misurati e si allargano
le PSF locali a una PSF gaussiana circolare comune per ciascuna coppia.
La scala fotometrica si ricalcola dalle aperture native delle stelle più
deboli. I residui delle stelle escluse dalla stima sono conservati nel JSON.

| Gaia source_id | Picco nella posa lunga / soglia amp B | Differenza a PSF comune, raggio 2,5″ | Differenza a PSF comune, raggio 3,5″ |
| --- | ---: | ---: | ---: |
| 4661793275884705536, isolata entro 2,5″ | 87,50% | −3,47% / +2,49% | −7,36% / +1,03% |
| 4661430230908578048, vicino debole | 86,91% | −5,72% / +0,66% | −8,04% / −0,50% |

Sono riportati minimo e massimo sui sei confronti. L'ampiezza varia con
posa breve e apertura anche dopo l'allargamento. Tutti i confronti condividono
la stessa posa lunga. La variabilità durante le osservazioni e la linearità
assoluta restano da misurare. Il risultato non chiude requisiti scientifici.

Le due esecuzioni hanno prodotto lo stesso SHA-256 per il JSON:
fb76edea20bd517dd816adb04e8f779db013e405bdd96f2ea8b6df8b9e36226e.
