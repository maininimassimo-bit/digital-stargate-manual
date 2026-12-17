# BKL-046 · Visite WFC3 ripetute nei prodotti delle associazioni MAST

La selezione precedente usava soltanto esposizioni indicizzate singolarmente. Questa estensione ha interrogato 1.130 identificativi di associazione da 339 visite preselezionate nel catalogo congelato. Le risposte complete, 55.940 record di prodotto, contengono 1.881 FLC pubblici distinti. L’unione dei prodotti per prefisso di visita e delle esposizioni già indicizzate ha fornito almeno nove candidati in 37 gruppi. Il raggruppamento per prefisso serve alla preselezione. Filtri, tempi e geometria sono riletti dalle intestazioni dei singoli FLC. [API dei prodotti MAST](https://mast.stsci.edu/api/v0/_services.html#mast-caom-products) · [Censimento precedente](../bkl046-wfc3-repeat-triplets-census-v1/README.md)

La lettura dei 448 prefissi FLC ha individuato cinque visite con tre pose a puntamento fisso in ciascuna banda, durata identica all’interno di ogni banda, intervallo entro 0,16 giorni e diametro di puntamento entro 30 secondi d’arco. Le intestazioni riportano stato nominale e calibrazioni richieste completate.

| Programma | Bersaglio | Visita |
| --- | --- | --- |
| 12751 | M15 | `ibv402` |
| 13392 | SN-2002HH-FIELD | `ic8sa1` |
| 13392 | SN-2004ET-FIELD | `ic8s01` |
| 14253 | SN-2009IB | `icxd01` |
| 15355 | SDSSJ134305.302+270623.97 | `ido202` |

Il primo programma in ordine numerico fornisce il lotto d’ingresso. Ho acquisito e verificato i nove FITS completi di M15, inclusi corrispondenza esatta con i prefissi, struttura e dimensioni di SCI, ERR e DQ e SHA-256 per ciascun prodotto. Gli ingressi su M15 devono ancora superare la verifica del supporto WCS comune, dell’isolamento delle sorgenti e della sensibilità ai picchi prima del confronto fotometrico. I rapporti di espansione e delle intestazioni e la ricevuta dei FITS completi sono stati riprodotti offline. Zero chiusure scientifiche.
