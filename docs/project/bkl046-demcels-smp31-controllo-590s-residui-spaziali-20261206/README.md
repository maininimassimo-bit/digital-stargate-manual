# BKL-046 · SMP31 · Controllo degli scarti spaziali con nucleo osservato

Per l'unica posa non satura da 590,7106 s si nascondono artificialmente
i pixel in cui ciascuna delle otto maschere proiettate da pose da 800 s
riporta DQ3 o DQ4. Si ricostruisce con sei pose indipendenti da 30 s,
poi si confrontano i prodotti con i pixel originali. Nel ramo a PSF
comune, il mascheramento avviene dopo il livellamento della PSF.
Le strategie ereditate sono base (scala da 2,5″ senza correzione
astrometrica stellare aggiuntiva) e shiftedWide (scala da 3,5″
con la correzione astrometrica stellare). Scala e disallineamento
variano insieme tra questi rami.

Tutte le 576 misure fotometriche del controllo di partenza sono
riprodotte entro 1e-12 in errore frazionario. A PSF comune:

| Raggio | Base entro ±5% integrato | Base entro ±5% integrato ma con residuo assoluto >5% | ShiftedWide entro ±5% integrato |
| --- | ---: | ---: | ---: |
| 1,5″ | 0/48 | 0 | 0/48 |
| 2,5″ | 27/48 | 27 | 0/48 |
| 3,5″ | 31/48 | 28 | 0/48 |

A 2,5″, il residuo assoluto dei pixel va da 5,10% a 7,90%
nel ramo base a PSF comune. Il ramo shiftedWide mantiene uno
scarto integrato positivo da 7,09% a 10,06%. Il totale assoluto
include rumore, ricampionamento e PSF residua. Il controllo mostra
che la misura integrata può superare il criterio anche in presenza
di scarti spaziali quando si conoscono i pixel nascosti.

Le 48 combinazioni per ramo condividono la stessa posa di verità
e riutilizzano pose brevi e maschere. Non costituiscono 48 repliche
indipendenti. L'esperimento conserva un dominio diverso dal recupero
di pose effettivamente sature e non isola la causa dei residui in
quel dominio o l'incertezza statistica del recupero.

Le due esecuzioni hanno prodotto lo stesso SHA-256 per il JSON:
57a483c8af643b0972e06e29c4d38a2cf965b6b3888313617417ebb7ed8ed435.
