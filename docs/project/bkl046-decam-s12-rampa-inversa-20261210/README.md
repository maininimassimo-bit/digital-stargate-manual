# BKL-046 · DECam S12 con ordine della rampa inverso

Sei nuovi estratti dalla notte del 21 luglio, con durate crescenti
1, 4 e 8 s, superano il controllo v452. Sulle tre notti, le
18 pose condividono tutti i 10.752 blocchi centrali per
amplificatore. L'ordine cronologico produce una correlazione
livello-tempo di circa +0,965 nella rampa crescente e −0,990
nelle due rampe decrescenti.

| Dati del fit | Notte esclusa | Correlazione nel fit | Condizionamento con offset, guadagno e tempo |
|---|---|---:|---:|
| Una rampa per ordine | 13 o 15 luglio | da −0,040 a −0,035 | 3,80 |
| Due rampe decrescenti | 21 luglio | circa −0,990 | 34,85–34,96 |

Con le due direzioni nel fit, aggiungere il tempo sposta la
stima dell'offset di 0,047–0,057 ADU RMS. Allenando sulle sole
rampe decrescenti, lo spostamento è 8,91–9,21 ADU RMS. In questo
secondo caso, sulla rampa crescente il P95 del modello che include
offset, guadagno e tempo arriva al 2,73%. Quello del solo guadagno
resta sotto lo 0,26% nello stesso confronto. Nel complesso, il
solo guadagno ha P95 inferiore a offset più guadagno in 25 dei
36 confronti posa-amplificatore.

La rampa crescente viene dal programma 2014A-0415, con
intestazioni osservative distinte dalla serie 2013A-9999.
Il risultato quantifica l'effetto sul disegno e la trasferibilità
osservata. Una sequenza intercalata nello stesso assetto serve
ancora per attribuire gli effetti al livello.

I sei estratti hanno DATASUM valido e CHECKSUM combinato
difforme. I duplicati su H: e sul K: fisico coincidono, così
come i due rapporti. Il registro e la conoscenza v454
conservano aperti tutti i 25 assi. Nessun avvio PixInsight.

Per riprodurre, conservare come cartelle sorelle i controlli
v452 e v453. Eseguire `acquisisci.py` per ricostruire la
selezione dal catalogo v452 e `misura.py` con le directory
dei due insiemi di estratti e un nuovo JSON di uscita.
