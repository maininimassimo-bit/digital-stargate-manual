# BKL-046 · SMP31 · Stelle luminose e deboli alla stessa PSF

Confronto sulle sei pose brevi e sulla stessa posa di riferimento da
590,7106 s del [riscontro precedente](../bkl046-demcels-smp31-controlli-luminosi-ripetizione-psf-20261206/README.md).
Per ogni coppia tutte le stelle vengono allargate alla stessa PSF
gaussiana circolare. La scala deriva dalla mediana delle stelle deboli
di addestramento dopo l'allargamento. Le stelle luminose e le stelle
deboli di verifica sono escluse dalla stima della scala. Il JSON conserva
i motivi di esclusione, i rapporti ammessi e i ranghi dei controlli
luminosi. Restano da 3 a 13 stelle di addestramento e da 4 a 15 di
verifica, a seconda della coppia e dell'apertura.

| Gaia source_id | Scarto rispetto alla mediana di verifica a 2,5″ | A 3,5″ |
| --- | ---: | ---: |
| 4661430230908578048, con vicino debole | −3,02% / +1,21% | −4,02% / +0,58% |
| 4661793275884705536, isolata entro 2,5″ | −1,30% / +3,08% | −3,31% / +2,35% |

Tutti i 24 rapporti luminosi cadono strettamente tra minimo e massimo
dei rapporti delle stelle deboli della stessa coppia e apertura. Questi
estremi sono descrittivi. I confronti condividono la stessa posa lunga,
riusano alcune stelle e hanno coperture di verifica diverse. Il test
non quantifica la linearità assoluta vicino alla saturazione né
l'incertezza del recupero del nucleo di SMP31.

Due esecuzioni hanno prodotto lo stesso SHA-256 per il JSON:
ba5613ff9bc652940b4ce4b9407691069fb419355af8fe6ebb1d974e700f692b.
