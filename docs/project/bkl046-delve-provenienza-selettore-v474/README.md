# BKL-046 — Provenienza del riferimento DELVE DR2 per NGC2207

Il controllo FILTER_COLOR/4 rilegge le risposte v455 per i quattro CCD e riapplica i tagli originali. Per i 294 oggetti qualificati interroga Astro Data Lab usando gli stessi identificativi DELVE. Confronta gli identificativi delle migliori esposizioni pubblicate per g e r con le 24 esposizioni dei manifest v442, v457 e v473. La replica dalla risposta CSV archiviata è identica.

Nessuna delle 24 esposizioni compare come migliore posa per la propria banda. La tabella pubblica identifica una sola epoca per 15 oggetti in g e 33 in r. Per gli altri, l'assenza di corrispondenze tra le pose migliori lascia aperta l'identità delle altre epoche che contribuiscono alla media. La pubblicazione elenca il programma 2021A-0275 tra i contributori. Restano da verificare tali appartenenze per le cinque notti anteriori alla pubblicazione. [Catalogo DELVE su Astro Data Lab](https://datalab.noirlab.edu/data/delve) · [Articolo e tabella delle colonne](https://arxiv.org/abs/2203.16565v1)

Sette notti sono successive alla pubblicazione del 30 marzo 2022 e quindi temporalmente distinte dalle pose della release descritta. Limitando il conteggio v473 alle due notti di questo gruppo, il selettore ha soddisfatto il criterio centrale in 2/8 confronti. Nelle altre due notti lo ha soddisfatto in 5/8. Il conteggio per sottogruppi è descrittivo. La separazione temporale non rende indipendenti lo strumento, la calibrazione o le stelle ripetute. L'asse resta aperto.

Il protocollo, lo script, la richiesta, la risposta e le due repliche sono custoditi sullo storage fisico. GitHub conserva il protocollo, lo script e i risultati aggregati con le impronte delle risposte.
