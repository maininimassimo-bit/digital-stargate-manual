# BKL-046 · Client PJSR del broker FITS

L'adattatore lega l'ingresso PJSR al protocollo PHOTOMETRY del supervisore. Richiede la coppia FITS per una visita, controlla il perimetro dei percorsi temporanei e le impronte, convalida la custodia prima di ogni apertura e lega gli oggetti finestra restituiti dal lettore ai percorsi consegnati. Il rilascio del broker avviene dopo che l'ingresso ha chiuso entrambe le finestre.

Il collaudo esegue il client a frame, l'ingresso, il calcolo e la custodia dei timbri con finestre e risposte testimone in Node. Tutte le 14 visite hanno riprodotto le 1.232 magnitudini di riferimento. Sono stati respinti percorso fuori perimetro, token errato, risposta di scambio incoerente, errore di apertura, riscalatura e perdita di validità. Due esecuzioni hanno prodotto rapporti identici.

Eseguire node verifica.cjs <geometria> <timbri> <intestazioni> <impronte> <riferimento> <nuovo-rapporto> con gli stessi ingressi del pacchetto Ingresso-PJSR. Le prove esercitano una connessione testimone per visita. Restano da verificare la connessione del launcher per l'intero tentativo, il processo PixInsight effettivo e la sua ammissione canonica R4.