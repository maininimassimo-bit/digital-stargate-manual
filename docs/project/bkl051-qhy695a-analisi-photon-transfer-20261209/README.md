# BKL-051 · Analisi photon transfer QHY695A

L'analizzatore è vincolato allo SHA-256 del piano di acquisizione F06. Per ciascuna delle due sessioni richiede i dodici livelli del piano, con due coppie disgiunte di flat e due di dark alla stessa esposizione per livello, più quattro coppie di dark alla durata minima. Verifica gli SHA-256 dei FITS e rifiuta il riuso dello stesso contenuto nelle due sessioni.

La misura sottrae il livello medio e la varianza temporale dei dark appaiati. La varianza temporale di ciascuna coppia è metà della varianza campionaria della differenza. L'analisi conserva i risultati delle due coppie e stima la pendenza con intercetta libera e con intercetta zero, separatamente per il pieno campo e la metà centrale di ciascun asse. Riporta i residui, il confronto tra sessioni e il rumore in ADU dei dark più brevi. Il controllo si ferma prima del fit in presenza dei codici UInt16 estremi, di segnale netto fuori ordine o di varianza netta non positiva. Il rumore a esposizione minima può contenere contributi ulteriori rispetto al rumore di lettura.

## Contratto di ingresso da verificare su Eagle

Il manifesto JSON proposto ha `schema: BKL051_QHY695A_FITS_ACQUISITION_V1`, `planSha256` e la lista `sessions`. Ogni sessione fornisce `id`, `startUtc`, `endUtc`, `shortestExposureSeconds`, `shortestDarks` e `levels`. Ogni livello fornisce `targetFraction`, `exposureSeconds`, `flats` e `darks`. Ogni elemento delle liste di fotogrammi ha `file` (nome semplice), `sha256` ed `exposureSeconds`. I primi due e gli ultimi due elementi sono le due coppie. Gli intervalli delle sessioni devono essere distinti e gli istanti devono includere il fuso orario.

Il lettore verifica un'immagine FITS primaria UInt16 della geometria congelata, il filtro dei flat, i parametri di lettura, l'identità della camera e la data di acquisizione. La tolleranza termica di ±1 °C intorno a −10 °C è un'ipotesi per questo ingresso, da confermare sul pilota. I nomi e i valori delle schede FITS sono espliciti in `analizza.py` e vanno confrontati con un fotogramma reale di Eagle prima di impegnare l'intera serie. Anche la stabilità del pannello, il riavvio tra le sessioni e l'effettivo raggiungimento dei livelli restano da documentare sul pilota. L'impronta dell'identità della camera proviene dal controllo locale e va passata come `--camera-id-sha256`. L'identità e la sua impronta non vengono emesse nel rapporto.

## Collaudo

Il collaudo con Python, Astropy e NumPy ha recuperato due pendenze imposte di 2,4 e 3,6 ADU/e⁻ entro il 3% in entrambi i rettangoli. Ha riletto 5.944.320 pixel da un FITS sintetico a pieno formato e verificato il rifiuto di riuso, camera, classe, impronta ed esposizione difformi. La prova applicativa su Eagle, le acquisizioni e la validazione del gain restano da eseguire.
