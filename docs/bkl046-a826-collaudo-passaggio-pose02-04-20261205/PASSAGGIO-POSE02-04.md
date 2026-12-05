# BKL-046 · Collaudo della sequenza A826 dopo la prima posa

Il collaudo su replica verifica il monitor Windows con l'impronta fissata, sostituendo programmi a valle, orologio di attesa e condizione di capacità. Il caso valido esegue sei operazioni per ciascuna delle pose 2, 3 e 4 mantenendo l'ordine. Un segnale di esaurimento memoria nella posa 2 ferma il passaggio alle due pose successive. Un cielo privo di convergenza, una ricevuta alterata della prima posa o il suo confronto assente bloccano tutte le operazioni a valle.

Due esecuzioni hanno prodotto rapporti byte-identici. Il collaudo non ha avviato QEMU o modificato le ricevute reali. Lo script Python riceve il percorso di un nuovo rapporto e usa PowerShell 7. [Collaudo del passaggio alle cinque combinazioni](../bkl046-a826-collaudo-passaggio-combinazione-20261205/PASSAGGIO-COMBINAZIONE.md)
