# M20 · Trasferimento della larghezza PSF da stelle isolate a coppie osservate

Si riproducono integralmente i banchi delle stelle isolate e delle 29 coppie PS1. Per ogni coppia si escludono dai donatori le stelle entro 15″ da uno dei membri. Il confronto usa la PSF nominale, una riscalata sulle stelle isolate ammissibili dell'intera visita e una riscalata sulle cinque più vicine alla coppia. Si sceglie un solo fattore per entrambi i membri. Posizioni di catalogo, pixel e fondo piano sono comuni. Nessun pixel della coppia entra nella scelta della larghezza.

| Donatori | Timbri con RMS minore | Variazione mediana RMS | Confronti fotometrici tra visite migliorati | Coppie con miglior scarto mediano |
| --- | ---: | ---: | ---: | ---: |
| Intera visita | 276/287 | −12,47% | 56/142 | 11/29 |
| Cinque più vicini | 255/287 | −11,77% | 55/142 | 10/29 |

La scelta più vicina vince sulla scelta globale per RMS in 27 timbri su 287, con 222 parità. Vince nella ripetibilità in 29 confronti su 142, con 83 parità. Il quinto donatore dista fra 79″ e 1.137″. Il fattore 0,90, al limite inferiore della griglia, è scelto in 259 timbri per la stima globale e in 249 per la stima con i cinque più vicini.

Il miglior adattamento dei timbri si trasferisce dalle stelle isolate alle coppie di questo campione. Su queste visite la ripetibilità fotometrica migliora in meno della metà dei confronti e la selezione di cinque donatori più vicini non dà un vantaggio sistematico. Una validazione fisica richiede stelle di riferimento più dense, una griglia che risolva il limite inferiore e osservazioni indipendenti. Nessuna prova nativa.

Per riprodurre, usare misura.py con le cartelle dei banchi delle stelle isolate M20, delle coppie PS1 M20 e della larghezza Orione, seguite da censimento M20, fonti M20 iniziali (sottocartella fonti), recupero visite M20 e un nuovo output. Impostare OPENBLAS_NUM_THREADS=1. Due esecuzioni hanno prodotto byte identici. [Riscontro precedente sulle coppie osservate](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/b17cc2ffc8b2965b749bf9b63c2a189cc65afd35)
