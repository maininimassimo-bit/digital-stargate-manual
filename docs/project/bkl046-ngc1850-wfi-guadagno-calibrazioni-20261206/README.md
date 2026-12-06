# Guadagno WFI da bias e flat delle notti 25 e 26 settembre 2002

L'archivio ESO ha fornito 12 grezzi di calibrazione del programma 69.D-0275(A), quattro bias e otto flat da schermo Hα. Modalità e velocità di lettura, identificativi dei chip e uscita sinistra coincidono con le pose scientifiche esaminate. Le coppie sono analizzate in 16 regioni fisse per chip e per coppia. La differenza fra flat è normalizzata per la diversa illuminazione, corretta con il rumore ricavato dai bias accoppiati e privata del piano locale prima di misurare la varianza. [Archivio ESO](https://www.eso.org/cms/eso-data/programmatic-access.html) · [Manuale WFI ESO](https://www.eso.org/sci/facilities/lasilla/instruments/wfi/doc/2P2-MAN-ESO-90100-0001.pdf#page=29)

| Notte scientifica | Chip | Coppie utili | Guadagno mediano per coppia, e⁻/ADU |
| --- | --- | ---: | --- |
| 25 settembre | CHIP1 | 2 | 1,897 e 1,902 |
| 25 settembre | CHIP4 / CCD53 | 2 | 1,896 e 1,898 |
| 26 settembre | CHIP1 | 1 | 1,883 |
| 26 settembre | CHIP4 / CCD53 | 1 | 1,883 |

La prima coppia del 26 settembre è respinta per segnale insufficiente, su entrambi i chip. Restano nel rapporto anche le regioni escluse per conteggi alti. La stima viene dai flat e dai bias dello stesso programma, non dai valori nominali CONAD dell'intestazione. I risultati sono per coppia e per regione, con una sola coppia utile nella seconda notte. Il rapporto non calibra il flusso assoluto o la risposta spettrale Hα.

I grezzi compressi, le espansioni FITS e le intestazioni sono su H:. Il manifesto riporta URL e SHA-256. Per riprodurre usare acquisisci.py, espandi.py e guadagno.py nell'ordine indicato, con la risposta TAP, il manifest delle intestazioni e le quattro pose scientifiche già fissate nel fascicolo WFI. Due esecuzioni del calcolo producono lo stesso SHA-256 1e8252435cc1fa6befb5eff7a64179bb0ddbc94a6705e288f1cf68656192a60c.
