# BKL-046, recupero del collegamento storico v72-v74

Il rendiconto v74 punta al rendiconto v72 storico della variante CFA. Il JSON originale recuperato sul volume O: ha SHA-256 b41bb7282ebd9518933289f273fa1d6439cdaf64ce9fb74b42620ccc2110346e. Coincide con il membro dello ZIP originale, con il riferimento del v74 e con l'impronta dichiarata dalla nota GitHub originale. La verifica risale anche lungo i riferimenti del v72 verso v71, v70 e v69.

I due v72 confrontati nella prima ricostruzione appartengono ad altre pubblicazioni e restano identificati nel dossier precedente. Questo riscontro risolve il collegamento esatto senza riscrivere i rendiconti storici.

Sono stati riletti 20 note dal commit fissato e 20 ZIP conservati sulla VM. Sono state ricalcolate le impronte di 316 membri e riletti 794 membri nei pacchetti interni. Il pacchetto completo su H: e K: comprende le note, gli archivi di sorgente e gli originali dei rendiconti usati nel confronto. Per riprodurre la verifica estrarre il pacchetto e avviare verifica.py con Python 3.10+.

[Prima ricostruzione](../bkl046-early-chain-v65-v74-audit-20261208/README.md)
