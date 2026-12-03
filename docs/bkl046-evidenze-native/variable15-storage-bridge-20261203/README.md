# BKL-046 · Storage del bridge Variable15

Il modulo riusa lettura stabile, controllo d’identità delle directory, creazione esclusiva e rilettura dello storage precedente. Verifica gli ingressi su O, espone in lettura solo il piano e convalida i 72 identificativi prima di sigillare il payload binario. Controlla l’identità della prenotazione e del processo tramite il verificatore fornito dal chiamante.

Il collaudo ha usato il parser di trasporto archiviato, la fixture effettiva di DSG-Shared e scritture NTFS in un registro di prova con prenotazione simulata. Ha riletto il payload identico dopo il sigillo e respinto otto casi, inclusi richiesta divenuta non corrente, nome inatteso, digest errato, campioni non finiti con digest ricalcolato, file già presente e secondo sigillo.

Per riprodurre usare copie locali di collauda.cjs e storage.cjs con il parser precedente, il payload simulato, una directory di prova nuova e un output. Il collaudo non ha interrogato il registro canonico e non ha eseguito PixInsight. Restano da collegare il verificatore effettivo del coordinatore, l’adattatore PJSR e la chiusura del bridge nel supervisore. [Formato del payload](../variable15-payload-bridge-20261203/README.md)
