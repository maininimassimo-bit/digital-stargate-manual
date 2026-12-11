# Riferimento numerico indipendente F06 per M51

Sono state verificate le impronte dei dieci flat XISF congelati di CAL-SERIES-04. La lettura riproduce le cinque coppie previste dal disegno. Per ciascuna coppia calcola, su tutto il fotogramma e nelle nove regioni predefinite, somme e somme dei quadrati in interi, media, varianza campionaria, minimi, massimi e conteggi dei valori estremi.

Ogni differenza a pieno fotogramma usa 5.944.320 pixel. Le medie sinistra meno destra vanno da −13,17 a +29,49 ADU. Le varianze spaziali delle differenze vanno da 262.370 a 262.839 ADU². Il file riporta anche i valori in unità normalizzate per il futuro confronto con il produttore PixInsight. Due esecuzioni hanno prodotto lo stesso JSON.

Il riferimento legge gli allegati UInt16 dichiarati nei file e non esegue PixInsight. Non determina guadagno, rumore di lettura, indipendenza delle coppie o accettazione scientifica. Per replicare, eseguire verifica.py con Python 3.12 e NumPy 2.3.5 passando la radice del materiale F06 M51 congelato.
