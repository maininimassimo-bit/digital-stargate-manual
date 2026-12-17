# BKL‑051 F06 · Controllo dell'ordine già presente nella catena congelata

La prova precedente riguardava il solo comparatore statistico regionale. La catena F06 include già un controllo più a monte. Il lettore ricostruisce i campioni UInt16 in ordine di riga e confronta l'impronta con quella del payload XISF custodito prima di conservare `CALIBRATION_XISF_INPUT_READ`. L'adattatore della coppia ripete la verifica su entrambi i frame prima di calcolare le statistiche.

Il replay esegue i cinque moduli congelati. Simula le sole API del lettore e dell'hash di PixInsight e usa le dieci immagini e le impronte indipendenti già verificate su DSG-Shared. I dieci ingressi nominali producono le ricevute previste. I dieci ingressi con la permutazione interna alla regione sono respinti prima della ricevuta. L'adattatore accetta le cinque coppie originali e respinge tutte le coppie alterate, sia quando si permutano entrambi i flat sia quando si permuta soltanto quello destro.

Il caso negativo può essere rilevato dal piano congelato, senza aggiungere una nuova condizione statistica. Resta da osservare la stessa catena con `ImageWindow` e `CryptographicHash` reali dopo l'ammissione R4. Nessuna prova nativa o accettazione scientifica è attribuita dal replay.
