# BKL-046 · A826 · Sensibilità alla finestra della riga OH

Le 24 IFU sono state rilette dai FITS scibasic con le impronte di
archivio. La finestra nominale ha riprodotto esattamente il rapporto
precedente in ogni slice. Sono state ricalcolate le mediane su
1.036 slice comuni a cinque finestre spettrali, sempre sui pixel
del rivelatore presenti e validi contemporaneamente nel cielo e
nelle quattro pose. Il confronto per IFU usa tutti i 10.626
sottoinsiemi da 20 IFU.

| Finestra | Posa 4 meno posa 3, mediana a pari peso per IFU | Intervallo sui sottoinsiemi | Mediane non positive |
|---|---:|---:|---:|
| Nominale | +0,353 | +0,288 a +0,360 | 0 |
| Bande laterali più vicine | +0,308 | +0,150 a +0,356 | 0 |
| Bande laterali più lontane | +0,482 | +0,328 a +0,653 | 0 |
| Nucleo più stretto | +0,168 | +0,008 a +0,376 | 0 |
| Nucleo più ampio | +0,221 | −0,008 a +0,410 | 715 |

Valori in conteggi/s. Solo il contrasto fra le pose 4 e 3 con il nucleo
più ampio ha sottoinsiemi con mediana non positiva. Tutti i contrasti
posa meno cielo restano positivi nelle cinque finestre e in tutti
i sottoinsiemi. Questi sottoinsiemi sono sovrapposti e l'intervallo
misura la sensibilità alla selezione delle IFU. Il controllo riguarda
i pixel del rivelatore prima della sottrazione del cielo e resta
distinto dalla convergenza della ricetta fisica e dal confronto sui cubi.

Sintesi e replica hanno SHA-256
ad350b78327c53c510815acea0c1a861eb8e57c8ced00cf0e7b2260ca47e0633.
Le due verifiche per gruppi hanno SHA-256
276e87acda2e73f337ddd1755b8df9025cb32c2560fbd6e6bcd15a81079d087b.
Tutti i 24 rapporti IFU e le repliche sono archiviati su H:.
