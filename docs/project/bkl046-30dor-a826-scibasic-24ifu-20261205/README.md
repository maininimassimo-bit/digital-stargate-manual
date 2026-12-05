# BKL-046 · Calibrazione A826 con gli ingressi integrali

Il guest Debian 12 su DSG-Shared ha letto in sola lettura i 13 ingressi della posa cielo e ne ha verificato gli SHA-256 prima di avviare MUSE 2.8.7. I file FITS integrali occupano un archivio TAR di 10.590.822.400 byte con SHA-256 595f7b1da7a6dce7ead31c153443c282e296920879880b4256d50444d395b64b. Il lotto usa due processi di ricetta alla volta e conserva i risultati separatamente per ciascun IFU.

| IFU verificato | Righe tabella | Righe con DQ diverso da zero | Tempo EsoRex | Picco RSS campionato |
| --- | ---: | ---: | ---: | ---: |
| 23 | 13.930.279 | 9.275 | 342 s | 1.397.296 KiB |
| 24 | 13.900.773 | 8.566 | 366 s | 1.395.088 KiB |

Le tabelle e le immagini calibrate sono state rilette dal trasferimento del guest e archiviate su H:. Per l'IFU 24, il pilota con copie limitate al canale e la nuova esecuzione con gli ingressi integrali producono dati identici byte per byte in tutte le undici estensioni FITS confrontate. Gli SHA-256 dei file FITS complessivi differiscono. L'uguaglianza qui attestata riguarda il contenuto delle estensioni, inclusi i byte di allineamento FITS.

Questo riscontro fissa i primi due IFU del lotto. Restano da verificare i risultati degli altri 22 canali, il modello del cielo e la replica del cubo storico. L'identità storica del profilo LSF rimane aperta. La prova è stata eseguita con EsoRex senza avviare PixInsight.

[Pilota IFU 24](../bkl046-30dor-a826-scibasic-ifu24-20261204/README.md) · [Protocollo storico](../bkl046-30dor-a826-protocollo-replica-20261204/README.md)
