# BKL-046 · Sensibilità alla copertura angolare del fondo di 30 Doradus

Lo script riproduce il rapporto lineare e lascia invariati i campioni dell’apertura. Rifà la stima del fondo con l’anello intero e omettendo a turno ciascun quadrante del piano tangente. Usa la stessa maschera per tutti i prodotti, applica la soglia originaria alla geometria residua, verifica il rango del piano e conserva copertura, condizionamento e residui.

Per T08 al centro MUSE (160, 288), raggio 3″, con anello intero il contrasto passa da −40,1 a +56,3 DN con fondo costante e da −93,8 a +20,6 DN con fondo piano. Per entrambi gli stimatori il cambio di segno sopravvive in una sola delle quattro omissioni (x ≥ 0, y ≥ 0). Le altre tre omissioni danno contrasti dello stesso segno. A 5″ il cambio di segno non compare nei cinque scenari con fondo costante né nei cinque con fondo piano.

Le omissioni condividono campioni e hanno geometrie diverse. Mostrano sensibilità al supporto spaziale e non stimano un intervallo di confidenza. Il dato limita l’uso del cambio di segno come evidenza di trasferibilità del fondo. Nessuna prova nativa, qualifica della PSF o validazione assoluta.

Per riprodurre usare gli ingressi del confronto precedente e un nuovo output. Lo script verifica le impronte del rapporto e del programma lineare prima di rieseguirlo. [Confronto con anello intero](../30dor-demcels-fondo-lineare-20261203/README.md)
