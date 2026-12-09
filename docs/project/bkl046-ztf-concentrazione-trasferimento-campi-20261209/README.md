# BKL‑046 · Trasferimento tra Orione e Trifida della scelta del filtro ZTF

Il confronto usa quattro notti di Orione e sei della Trifida, senza date in comune. Ho convertito la metrica di Orione da logaritmi naturali a magnitudini e riprodotto i P90 archiviati. La scelta del filtro minimizza la mediana dei P90 su un campo. Sull'altro campo restituisco la differenza rispetto alla ricetta con la mediana locale più bassa.

| Campo usato per scegliere | Ricetta scelta | Migliore sul campo di verifica | Aumento del P90 mediano |
| --- | --- | --- | ---: |
| Orione | Filtro empirico | Filtro da intestazione | 0,00393 mag |
| Trifida | Filtro da intestazione | Filtro empirico | 0,03519 mag |

Per distinguere la dimensione del campione dall'effetto della coppia, ho estratto 8.192 sottoinsiemi da sei stelle per ciascuna delle due partizioni di Orione. Ogni estrazione riusa le stesse stelle per entrambe le coppie e tutte le ricette. Nella prima coppia il filtro empirico migliora il P90 rispetto all'assenza di filtro in tutti i sottoinsiemi. Nella seconda lo migliora nel 52,1% e nel 45,3% delle estrazioni, rispettivamente nei due gruppi. Le estrazioni sono sovrapposte e descrivono la sensibilità sul campione osservato.

La classifica delle ricette dipende dai campi osservati. La prova non separa le differenze di campo, filtro e acquisizione. Il controllo riguarda la stabilità del rapporto fra aperture di 3 e 7 pixel. Restano aperte la calibrazione del flusso assoluto e la verifica nativa.
