# Ricerca della sorgente 617 nei cataloghi spettroscopici pubblici della LMC

Sono state confrontate tutte le 1.471 righe delle quattro tabelle selezionate con la posizione ICRS di Gaia EDR3 4661271076597871488. Nessuna cade entro 2 arcsec. Le separazioni dei candidati più vicini sono 543,42 arcsec per le 579 stelle con emissione Hα, 394,50 e 120,51 arcsec per le 169 e 460 nebulose planetarie e 6.187,29 arcsec per le 263 stelle AAOmega. Le separazioni sono sferiche e ricavate dalle colonne coordinate J2000 del servizio.

- [Catalogo stelle in emissione di Reid e Parker](https://cdsarc.cds.unistra.fr/viz-bin/cat/J/MNRAS/425/355)
- [Catalogo nebulose planetarie di Reid e Parker](https://cdsarc.cds.unistra.fr/viz-bin/cat/J/MNRAS/373/521)
- [Catalogo AAOmega di Evans e collaboratori](https://cdsarc.cds.unistra.fr/viz-bin/cat/J/A+A/584/A5)

Il riscontro esclude un'associazione in queste pubblicazioni. Il campione dipende dalla selezione originaria e non misura la completezza degli archivi o l'assenza di emissione in 617. I TSV originali sono conservati su H:. Il manifesto indica gli URL e le impronte delle risposte salvate. Gli header del servizio possono includere un timestamp quando i TSV vengono riscaricati.

Eseguire incrocio.py con la cartella dei tre TSV e un nuovo output, usando Astropy. Due esecuzioni sui file archiviati hanno prodotto rapporti identici.
