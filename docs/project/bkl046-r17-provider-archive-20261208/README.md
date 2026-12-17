# BKL-046 · Pubblicazione atomica e controllo prima del rilascio

Il provider candidato verifica lunghezza e impronta dello ZIP prodotto dallo snapshot. Prepara lo ZIP e il rendiconto in una directory intermedia, li rilegge e pubblica la coppia con una rinomina NTFS senza sostituzione. Prima di procedere al rilascio, fissa e ricontrolla l'identità della directory pubblicata, l'elenco dei due membri e i byte di entrambi i file.

La replica su DSG-Shared esercita il provider candidato e le primitive NTFS effettive. Solo il caso integro supera il controllo che precede il rilascio. Sono respinti un rendiconto alterato, una directory sostitutiva con gli stessi byte, un membro aggiunto, uno ZIP difforme dallo snapshot, una collisione e un'interruzione simulata prima o dopo la rinomina. Nell'ultimo caso l'archivio finale esiste, ma il provider non conferma la finalizzazione.

Il banco sostituisce le dipendenze di ammissione e dello snapshot con ingressi controllati. Usa un processo testimone per verificare l'uscita senza avviare PixInsight. Il risultato non esercita il rilascio formale R4, la perdita di alimentazione o la catena nativa completa. R17-01 e la revisione del launcher integrato restano aperte.

Per riprodurre da una copia estratta su DSG-Shared, eseguire con Python 3.12:

    python -I -S -B collauda.py replica.json

Il banco usa una directory temporanea locale su O: e richiede un nome di riscontro assente.