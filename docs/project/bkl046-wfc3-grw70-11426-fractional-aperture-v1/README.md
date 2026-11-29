# BKL-046 · Peso frazionario dei pixel al bordo delle aperture di iaau61

Ho confrontato due modi di integrare le stesse aperture da 5 e 10 pixel. Il primo include il pixel intero se il suo centro cade nel cerchio. Il secondo pesa il pixel secondo la frazione di area del quadrato coperta dal cerchio, con griglie da 8×8 a 64×64 per i soli pixel al bordo. Tengo fissi per ciascun offset il centro, la correzione PAM e la stima di fondo. Un pixel che interseca il cerchio deve superare interamente i controlli DQ e ERR, anche se il suo centro è esterno. [Protocollo](protocollo.json)

Dei 150 abbinamenti fra posa e offset, 113 sono validi con entrambe le geometrie. Due erano già esclusi con i pixel interi e altri 35 sono esclusi per il supporto dei pixel al bordo. La configurazione nominale non è disponibile a supporto frazionario comune. Il confronto usa soltanto gli offset ammessi da entrambi i metodi. [Riscontro](riscontro.json)

Per F438W−F814W restano dieci offset comuni. L’intervallo fra gli scarti va da 13,79 a 20,13 mmag con pixel interi e da 16,04 a 19,14 mmag con peso frazionario. Con offset indipendenti per posa, il peso frazionario dà da 8,25 a 26,76 mmag. Nello stesso confronto, il passaggio da 32×32 a 64×64 cambia la crescita d’apertura di una singola posa al massimo di 0,021 mmag. La pesatura riduce la sensibilità agli offset comuni sul supporto ammissibile e lo scarto resta positivo. Il risultato riguarda una sola visita e assume segnale uniforme all’interno di ciascun pixel. FILTER_COLOR/2 resta aperto.

