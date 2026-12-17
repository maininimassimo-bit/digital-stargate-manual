# BKL-046 · Provenienza dei master DECam per Orion

Le intestazioni InstCal delle esposizioni rappresentative 728257 e 819786 identificano bias, dome flat, star flat e correzione di illuminazione per N5 e N17. La ricerca nel catalogo pubblico NOIRLab ha esaminato 46 intestazioni primarie nelle finestre temporali registrate. Il nome interno FITS identifica i quattro bias e dome flat citati, due per ogni notte. I sottoinsiemi scaricati contengono la primaria e i due CCD previsti e hanno superato la verifica dei checksum FITS presenti.

| Master citato | 2018 | 2019 |
| --- | --- | --- |
| Bias | Identificato e verificato | Identificato e verificato |
| Dome flat r | Identificato e verificato | Identificato e verificato |
| Star flat | Nessun prodotto esatto nelle ricerche eseguite | Nessun prodotto esatto nelle ricerche eseguite |
| Correzione d'illuminazione | Un candidato con prefisso corrispondente | Nessun prodotto esatto nelle ricerche eseguite |

Il dome flat 2018 compare con tipo di catalogo `zero`. Il nome FITS interno corrisponde al riferimento `FLATFIL` e la mediana dei pixel centrali è circa 0,99 su entrambi i CCD. Il nome e i pixel del candidato d'illuminazione 2018 restano trattati come riscontro di catalogo finché non è dimostrata l'identità operativa.

I due bias e i due dome flat hanno array 4088 × 2040. Le immagini InstCal di queste esposizioni hanno array 4094 × 2046. Le geometrie vanno registrate esplicitamente prima di applicare i master. Il risultato rende disponibili i dati per isolare bias e dome flat, mentre i modelli spaziali di cielo e gli effetti residui restano da verificare. Nessuna prova nativa o chiusura scientifica.

[Guida NOIRLab ai master DECam](https://www.ctio.noirlab.edu/noao/sites/default/files/DECam/DECamUG_v2.0.5-ARW.pdf#page=30)

## Riproduzione

`cerca.py` registra le finestre iniziali. `cerca-estesa.py` verifica le impronte delle risposte già archiviate, aggiunge la finestra 2019 e confronta i nomi interni e gli alias. `acquisisci.py` verifica le impronte, il nome primario, gli HDU, le identità fisiche e i checksum presenti per i quattro master esatti.

