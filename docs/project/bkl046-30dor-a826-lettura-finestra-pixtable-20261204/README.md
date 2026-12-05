# BKL-046 · Lettura a finestre di una tabella di pixel MUSE

Il set di test AIP del 3 settembre 2015 include muse_test_dar_check_pixtable.fits, derivata da due tabelle di esposizione PreDryRun001, IFU 12 e 13. Il riferimento AIP usa una tabella binaria FITS. Ho ricreato localmente le stesse sette colonne come estensioni FITS immagine, il formato registrato per A826. Il test confronta direttamente la finestra nell'immagine convertita con i valori letti dalla tabella binaria originale. [Distribuzioni e dati di test AIP](https://data.aip.de/projects/musepipeline.html) · [Descrizione ESO dei formati delle tabelle di pixel](https://ftp.eso.org/pub/dfs/pipelines/muse/muse-pipeline-manual-2.10.14.pdf#page=136)

| Misura | Esito |
| --- | ---: |
| Righe originali | 3.834.333 |
| Righe nella finestra inclusiva 6563–6575 Å | 9.920 |
| Colonne identiche byte per byte nella finestra | 7 |
| Byte letti per blocco di una colonna, con 997 righe | 3.988 |
| Payload letto dal selettore con 997 righe per blocco | 16.414.092 byte |
| Payload letto dal selettore con 16.384 righe per blocco | 29.886.324 byte |
| File di prova nel formato FITS immagine | 107.395.200 byte |

Le esecuzioni con blocchi diversi restituiscono gli stessi indici e valori in ordine originale. Il selettore attraversa la sola colonna spettrale e legge le altre soltanto nei blocchi con almeno una riga utile. I valori riportati sono byte richiesti dal selettore. La preparazione del FITS e il confronto con Astropy sono operazioni separate. Il test verifica la lettura, mentre restano aperti i metadati delle tabelle ritagliate, i bordi del kernel e la parità del drizzle. Le tabelle originali A826 restano da rigenerare.

SHA-256 del pacchetto AIP 31a88d6fbfc0b8b9444d9e4039d01059988fdbc035a74f1bce149f8dd80e9474. SHA-256 dei due riscontri 7d8e6f3f103f4aca23a68e20952b3386424e74ca7ec18bee30d573d1606a3519. Gli originali di prova sono archiviati su H:.

[Script](verifica.py) · [Riscontro](riscontro.json)
