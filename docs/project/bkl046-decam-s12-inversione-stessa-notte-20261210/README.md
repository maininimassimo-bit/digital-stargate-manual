# BKL-046 · ordine inverso nella stessa notte con DECam S12

Otto dome flat r del programma 2014A-0415, due per durata e
sequenza, hanno la stessa geometria S12 e lo stesso azimut di
cupola registrato (224,306°). Le sequenze hanno ordini opposti:
4→8 s e 8→4 s. Tutti i 10.752 blocchi centrali per amplificatore
passano il controllo comune.

La correlazione livello-tempo vale circa +0,979 e −1,000
nelle singole sequenze. Combinandole, vale circa −0,134 sul
tempo assoluto e −0,071 sul tempo centrato per sequenza.
Il modello offset-guadagno ha numero di condizionamento 6,23
e arriva a 6,30–6,31 aggiungendo il tempo assoluto.

Nel trasferimento in entrambe le direzioni, il modello di
solo guadagno ha P95 dello 0,111–0,140% contro lo 0,117–0,156%
con offset e guadagno. Il solo guadagno è migliore in tutti
e 16 i confronti posa-amplificatore. Si tratta di due sequenze
della stessa notte, distribuite su 3 h 19 min. Lo stesso
programma e lo stesso azimut riducono la differenza di
configurazione osservabile. Restano da controllare la
stabilità del campo di cupola e il bias.

I quattro nuovi estratti hanno DATASUM valido e CHECKSUM
combinato difforme. Le copie e i rapporti su H: e sul K:
fisico coincidono. La conoscenza e il rendiconto v455
conservano aperti tutti i 25 assi. Nessun avvio PixInsight.

Il controllo usa come cartelle sorelle v452 e v454.
`acquisisci.py` ricostruisce la selezione tardiva dal
catalogo v452. `misura.py` accetta la directory degli
estratti precoci, quella degli estratti tardivi e un nuovo
percorso JSON di uscita.
