# BKL-046 | Recupero dell'intento RQ e della custodia firmata

Prima della firma RQ, il testimone restituisce un fascicolo contenente l'intento V1, la busta firmata dal custode e un sigillo Ed25519 del testimone. Il sigillo impegna le impronte delle due buste e del contesto esatto. Il firmatario pubblica il singolo file .intent con creazione esclusiva, sincronizza il file e ne verifica la rilettura prima di usare la chiave RQ. Le chiavi pubbliche dei quattro ruoli devono avere codifica DER SPKI canonica e distinta.

Il lettore separato verifica sigillo, firma del custode e impronta del contesto, poi passa l'intento interno al verificatore V1, insieme alla ricevuta ARB e all'eventuale ricevuta RQ. La presenza di evidenza difforme rende il tentativo incerto o rifiutato, trattiene il lotto e impedisce una nuova firma. Anche la strada del risultato già esistente verifica il fascicolo prima di riconoscere la ricevuta.

Il banco riproduce i 14 scenari precedenti e aggiunge tre riletture dopo l'arresto vero del firmatario. Le tre varianti sostituiscono la busta di custodia con una diversa, firmata dalla stessa chiave, alterano l'intento interno o accorciano il fascicolo. Tutte sono respinte, conservano i byte ricevuti per l'ispezione e impediscono una nuova firma RQ. Il codice di uscita del processo arrestato è 74. Nelle tre prove di alterazione la firma precedente è già stata invocata una volta al momento dell'arresto. Con un fascicolo integro rimangono verificabili sia l'intento senza ricevuta sia l'abbinamento fra intento e ricevuta pubblicata.

Le alterazioni sono esercitate su copie NTFS temporanee con chiavi effimere. La prova copre l'arresto del processo e la rilettura da un altro processo. Restano da qualificare la custodia fra servizi distinti, la scomparsa contemporanea di tutte le evidenze e il comportamento in caso di perdita di alimentazione. Nessun accesso al registro canonico, nessuna ammissione R4 e nessun avvio PixInsight.

Riproduzione su DSG-Shared con collauda.py usando il Python del firmatario e le opzioni -I -S -B.


Il controllo separato collauda-der.cjs, eseguito con Node del firmatario, verifica che una SPKI con byte finale sia accettata e normalizzata dal parser Node, ma respinta nel controllo di codifica esatta. La stessa prova accetta la chiave canonica.
