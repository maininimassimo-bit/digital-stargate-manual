# BKL-051 M51 · Ingresso F06 a dieci flat

La proiezione F06 attuale respinge la serie M51 CAL-SERIES-04 perché accetta esattamente cinque file. Il binding PJSR installato nel candidato esige cinque sorgenti in due controlli distinti. Il produttore di coppie, invece, contiene già il ramo per dieci sorgenti.

Il collaudo usa il sorgente integro del pacchetto F06 con una proiezione candidata limitata alla proposta M51 esatta. La proiezione respinge un gruppo diverso e lo scambio di due sorgenti. Dieci file reali, 118.958.080 byte in totale, sono stati copiati temporaneamente su O: e riletti due volte sullo stesso handle per ciascun file con i lock Win32 originali. Header, payload e ordine corrispondono alla proposta e producono cinque coppie adiacenti. Il renderer Python ha prodotto sette buffer di configurazione e programma in memoria. I file temporanei e i lock del collaudo sono stati rimossi al termine.

Due repliche hanno prodotto lo stesso riscontro su K:. Restano da adattare i due controlli PJSR, congelare un ingresso operativo distinto per M51 e sottoporlo alle revisioni prima di un'ammissione R4. Nessuna installazione o esecuzione dei buffer generati. Nessun avvio PixInsight. [Proposta descrittiva M51](../bkl051-m51-proposta-pair-offline-20261204/README.md)
