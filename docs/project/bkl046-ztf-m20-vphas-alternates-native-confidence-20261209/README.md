# BKL-046 — Verifica delle alternative VPHAS+ per M20 con letture parziali

La prova usa le 154 celle del protocollo M20 e le 39 posizioni non qualificate dalla coppia originale. Le richieste HTTP Range hanno letto 4.694.400 byte dalle intestazioni dei tre prodotti scientifici candidati e delle due mappe di confidenza. Sono state indicizzate 160 estensioni FITS. Le 96 associazioni tra CCD scientifici e di confidenza coincidono per nome e dimensioni. Il DataLink identifica le stesse mappe associate alle nuove esposizioni. [Accesso programmatico ESO](https://archive.eso.org/cms/eso-data/programmatic-access.html)

| Coppia NB659/r | Celle aggiuntive, geometria senza vincolo CCD | Celle aggiuntive, stesso CCD nelle due bande |
| --- | ---: | ---: |
| `10:20:39.180 / 10:20:41.167` | 9 | 9 |
| `10:19:39.233 / 10:20:41.167` | 9 | 3 |

La seconda alternativa non può raggiungere il minimo di 124 celle. Per la prima sono state lette quattro porzioni delle mappe di confidenza, 11.493.376 byte in tutto. Tutti i 25 campioni di ciascuna delle nove celle candidate raggiungono confidenza almeno 90 in entrambe le bande sullo stesso CCD. Il limite complessivo rimane 124, con 39, 27, 26 e 32 celle nei settori. Servono ancora i pixel scientifici finiti e un fit del continuo qualificato per rendere misurate tutte le 124 celle. Nessuna maschera è stata applicata a ZTF.

L’archivio conserva le intestazioni, le risposte DataLink e le porzioni originali delle mappe di confidenza. Due repliche del conteggio geometrico hanno prodotto SHA-256 `aff9097a53e8dc92594952fd3d030b8c020c1cf0b0eccf3328d20aea1d4e51f9`. Due letture delle fasce di confidenza hanno prodotto lo stesso insieme di impronte e lo stesso risultato `a9a7f8065469b70b25c95ee81fb9dffda3fe6513a90d375de8a6e770c53ebb9f`. I programmi `misura.py` e `confidenza.py` ricevono la radice H:, le directory della prova Orione/M20, del Cigno, dei ritagli M20 a 1800 arcsec, del controllo DQ in coordinate celesti e del precedente confronto con le impronte geometriche, il runtime scientifico NumPy/Astropy e un nuovo percorso JSON. L’ultimo argomento è l’impronta delle intestazioni per `misura.py` e una cartella di uscita assente per le fasce di `confidenza.py`.

Based on data obtained from the ESO Science Archive Facility with DOI: [10.18727/archive/65](https://doi.org/10.18727/archive/65).
