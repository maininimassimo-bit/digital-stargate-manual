# M20 · Centri delle stelle isolate nelle dieci visite del test blend

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

Si riproduce il banco delle larghezze e si misurano i centri dei timbri con una griglia da 0,1 pixel fra −0,6 e +0,6 pixel per asse. Si mantiene il supporto 9×9, la maschera e il fondo piano. La PSF centrale ha fattori di larghezza 0,90, 1,00 e 1,10. Per ogni stella si confrontano gli stessi timbri con soluzioni interne alla griglia. Tutte le 300 combinazioni stella–visita previste hanno una soluzione utilizzabile per i tre fattori.

Nelle 40 verifiche visita–partizione, la mediana dello scarto radiale dalla posizione di catalogo è 0,10 pixel. Il confronto include 600 valutazioni riservate, perché le partizioni RA e Dec riusano le stesse stelle. In due valutazioni lo scarto è di almeno mezzo pixel. La correzione mediana stimata sulla metà opposta del campo lascia due valutazioni sopra o alla soglia e riduce la mediana in una delle 40 verifiche. La variazione del centro attribuibile ai due fattori di larghezza ha P90 fra 0,10 e 0,14 pixel nelle singole verifiche.

Lo spostamento di mezzo pixel del test blend è ampio rispetto alla maggior parte degli scarti osservati sulle stelle isolate. Gli scarti combinano WCS, catalogo, quantizzazione della griglia e scelta del profilo. Restano aperti gli errori posizionali nelle scene affollate e la qualifica PixInsight.

Riprodurre con verifica.py, gli stessi quattro percorsi del banco di larghezza empirica e un nuovo output. Due esecuzioni hanno prodotto byte identici. [Rapporto della larghezza empirica](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/2d2db10968ba0f19fcfdf3ba7293f14859e456f5)
