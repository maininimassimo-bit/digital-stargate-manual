# BKL-046 — Ingresso del padre IGAPS su DSG-Shared

Il preflight rilegge i quattro file installati del coordinatore R4 e verifica i runtime, il pacchetto del padre e la separazione fra dispatch e risultati numerici. Il processo isolato di acquisizione riceve i moduli Python già verificati dal padre. Il collaudo lo avvia con un'identità incompleta e verifica il rifiuto prima dell'apertura di una finestra.

Il rapporto usa descrittore, policy e record di fiducia temporanei per esercitare il preflight sul coordinatore installato. Verifica nove rifiuti, inclusi i percorsi coincidenti o annidati, e separatamente il rifiuto dell'identità incompleta. Il collaudo si ferma prima del servizio del padre, della richiesta di ammissione e dell'avvio di PixInsight.

Per una prova nativa restano da integrare e qualificare il launcher completo, il collegamento alla rilettura effettiva dei due archivi e il trasporto su Qt. ARB, RQ e il coordinatore devono riferirsi al pacchetto esatto destinato all'esecuzione.