# BKL-046 · Capienza osservativa di ZTF DR3 per la conferma IA

Il calcolo legge solo l'elenco SCI congelato. Conta 13 503 001 righe prodotto e 142 righe vuote dopo l'intestazione. Le righe di prodotto coprono 508 date UTC tra il 20 marzo 2018 e il 30 dicembre 2019. Nessuna immagine o etichetta è stata aperta. [Specifiche dell'elenco ZTF DR3](https://irsa.ipac.caltech.edu/data/ZTF/docs/releases/dr03/ztf_release_notes_dr03.pdf#page=8)

| Ambito | Prodotti | Date UTC | Massimo di coppie con campo e data distinti |
| --- | ---: | ---: | ---: |
| Elenco SCI completo | 13 503 001 | 508 | Al più 508 per il vincolo sulle date |
| ZTF r, CCD08/Q1, esclusi i tre campi ZTF noti | 117 408 | 486 | 486, verificato con certificato di copertura minima |

Il sottoinsieme r contiene 1 221 identificativi di campo e 76 097 coppie campo–data. Sono esclusi i campi già documentati per Orione, M20 e IC 1805. L'accoppiamento massimo e la copertura minima certificano l'ottimo per il grafo dei soli metadati. Restano da verificare sovrapposizioni di cielo, calibratori condivisi, conoscenza precedente e separazione delle etichette.

La quota 721 è quella illustrativa del disegno a campione fisso, con 70 limiti simultanei e zero eventi. Il sottoinsieme manca di 235 unità sotto quella regola, prima di ogni verifica di indipendenza. Anche contando tutte le date della release, il divario sarebbe di almeno 213. Con indipendenza e zero eventi ipotetici, 486 unità darebbero un limite unilaterale di circa 1,48% alla stessa allocazione dell'errore. Nessun rischio di modello è stato stimato e nessuna unità è stata ammessa alla conferma.

Il fascicolo interno BKL046-IA-ztf-dr3-capacita-v1.zip, SHA-256 `b95aa531841b8197c190b9f94916f7de43a496293e9da5bc45bc1661445c4eec`, ha riprodotto il rapporto byte per byte dallo storage di progetto.
