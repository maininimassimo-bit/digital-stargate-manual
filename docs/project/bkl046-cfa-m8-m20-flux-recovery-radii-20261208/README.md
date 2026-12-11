# BKL-046 | Recupero del flusso nei mosaici Canon RGGB M8–M20

Due profili gaussiani sintetici, con sigma 0,95 e 1,80 pixel, sono stati campionati usando la trasformazione mosaico nominale congelata. Per ogni posa il segnale di ingresso è identico fra i due metodi e le tre geometrie confrontate. Il segnale modello percorre un accumulatore separato con le maschere delle 14 pose reali, le stesse interpolazioni e lo stesso deposito. Le mappe di copertura coincidono esattamente con quelle del calcolo reale, che riproduce il riscontro storico completo.

L'errore è la differenza percentuale rispetto al modello ideale campionato sulla griglia di uscita, misurato con la stessa apertura, la stessa maschera comune e lo stesso fondo planare sull'anello 9–12. Abbiamo usato le coorti reali congelate di 38 sorgenti R, 53 G e 38 B. I rapporti riga per riga sono ordinati come starOrder, metodo (CFA diretto, debayer prima), metà (0, 1) e larghezza (0,95, 1,80). Il P90 dell'errore assoluto combina sorgenti e metà. La frazione ideale rispetto all'integrale analitico del profilo è riportata separatamente.

Il CFA diretto restituisce un P90 dell'errore inferiore in 106 celle su 108. Le due eccezioni interessano il profilo largo in R con raggio 8. La preferenza per il recupero del flusso coincide con quella per la ripetibilità sulla fotometria reale in 62 celle su 108. In B, con raggio 4 e profilo largo, il vantaggio del CFA diretto nel recupero è di 3,26–3,28 punti percentuali nelle sei combinazioni. Il debayer applicato prima resta più ripetibile sui dati reali in tutte e sei.

Il modello gaussiano condiviso e il supporto fissato isolano il trasferimento introdotto dal ricampionamento. Per estendere il risultato servono profili reali e riferimenti indipendenti. Il numero di esecuzioni native e di chiusure scientifiche resta zero.

Il protocollo è stato fissato prima del calcolo. Due esecuzioni distinte hanno prodotto i medesimi byte per riscontro.json e campioni.json. Per la replica, recupero.py riceve nell'ordine le cartelle dei due driver congelati, lo ZIP dei mosaici, il riscontro storico dei raggi e una cartella di uscita vuota.
