# BKL-046 · Soglie di abbinamento ZTF M20

Sul campione congelato di 56 visite, il generatore individua i 26 livelli esatti ai quali una nuova coppia Luna–controllo dello stesso anno diventa ammissibile. A ogni livello enumera tutte le assegnazioni di massima copertura, con gli stessi sei criteri di somiglianza del piano di partenza. Riproduce esattamente i conteggi e gli esiti ai livelli stretto, doppio e con il solo vincolo dell’anno.

Il contrasto mediano di intensità resta positivo in tutte le assegnazioni a ogni livello ammissibile. Il minimo globale è +263,43 DN e il massimo è +1.391,26 DN. Il contrasto dei secondi momenti corretti cambia segno fra gli abbinamenti già a 1,1000 volte le tolleranze originali. A quella soglia va da −7,12 a +34,18 DN² con due coppie abbinate. Il contrasto robusto basato sulla MAD cambia segno da 1,1267 volte le tolleranze originali. Il suo intervallo è −3,17 a +40,13 DN², ancora con due coppie abbinate. La soglia minima per raggiungere cinque coppie è 1,8962 volte le tolleranze.

Eliminando un solo criterio alla volta al livello stretto, la copertura massima sale da una a tre coppie se si omette la differenza di seeing o la distanza temporale, e a due se si omette il seeing medio. Omettere singolarmente gli altri tre criteri lascia una sola coppia. Questo controllo descrive la fragilità del campione rispetto alla selezione e conserva tutte le alternative.

Gli esiti condividono le stesse visite. Il confronto non assegna probabilità alle alternative, non attribuisce causalità alla Luna e non chiude assi scientifici BKL-046. Due esecuzioni hanno restituito JSON identici. Nessun avvio PixInsight.

Riproduzione dall’archivio estratto con Python isolato: python -I -S -B misura.py fonti riscontro-replica.json. Gli ingressi sono il precedente dossier di abbinamento al commit 861d696406051bd72a76fb4f2a56501896f47265.