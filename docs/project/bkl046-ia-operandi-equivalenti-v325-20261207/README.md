# BKL-046 · Equivalenza degli operandi su conoscenza v325

Le due rappresentazioni esprimono le stesse undici domande sulla stessa catena v325. L’adattatore scambia gli operandi e inverte la relazione quando necessario. Il comparatore deterministico conferma la stessa etichetta attesa in tutti i 33 confronti appaiati per seed. Modello, istruzione, decodifica e corpus sono comuni. Il modello viene eseguito localmente su CPU in modalità offline.

| Rappresentazione | Corrette su 33 | Astensioni su casi decidibili | Errori su casi decidibili |
| --- | ---: | ---: | ---: |
| Ordine canonico | 17 | 8 | 8 |
| Operandi scambiati | 15 | 18 | 0 |

Le 12 coppie con prompt identico hanno mantenuto la stessa etichetta. Fra le 21 coppie con rappresentazioni diverse, 15 cambiano etichetta e coinvolgono sette domande. La forma scambiata riduce gli errori espliciti in questo campione ma aumenta le astensioni, a parità di semantica. Il campione usa domande già note e lo stesso modello con tre seed. VERSION_BACKEND/2 e VERSION_BACKEND/3 restano aperti.

Eseguire `verifica.py` con runtime locale, radice dei fascicoli, `protocollo.json` e nuova directory di uscita. Il fascicolo precedente del commit `f49e3d7dc8e62000fe8a704697f8e0cadffa5fdb` fornisce verificatore e protocollo di partenza. Le due repliche hanno prodotto ricevute identiche.