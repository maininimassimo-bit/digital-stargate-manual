# BKL-046, rilettura v571 in streaming su H: e K:

La capsula storica di 35.754.463 byte coincide sulle due copie. Il nuovo verificatore rilegge integralmente il JSON v1.146 di 1.153.824.341 byte, il prefisso, le 141 sezioni, i 708 rapporti incorporati, i 32 membri diretti e i 69 membri annidati. I file e gli intervalli coincidono con il manifesto riservato congelato. La rilettura della conoscenza usa blocchi fino a 1 MiB e non scrive un temporaneo decompresso. I piccoli contenitori annidati vengono verificati in memoria con un limite per contenitore.

Il controllo rileva byte alterati, troncamento, intervalli con lacune o sovrapposizioni e un'impronta di rapporto difforme. Un caso aggiuntivo verifica gli intervalli che attraversano più blocchi. La capsula e il manifesto riservato restano sui volumi di progetto. Il verificatore accetta i percorsi del manifesto riservato e delle due copie come argomenti, con Python 3.11 o successivo.

L'attestazione copre la custodia locale. Per la consegna integrale su GitHub restano da documentare la destinazione effettiva, chi può accedere, lo scopo d'uso e la copertura dei contenuti misti. Il publisher storico è rimasto fermo.
