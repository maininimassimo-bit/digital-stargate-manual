# BKL-046 · Iniezioni Moffat su fondi DECam v589

Sono stati verificati i FITS scienza e DQ di sei visite DECam S12 conservate sullo storage fisico. Una griglia fissata prima dell'esecuzione ha fornito 6.734 ritagli utilizzabili. In ciascuno è stata iniettata una sorgente Moffat integrata sui pixel. Il flusso di riferimento è la somma del solo bersaglio nell'apertura. La misura primaria include il cielo osservato e non sottrae la misura del ritaglio prima dell'iniezione. Sono confrontati media del cielo, piano ai minimi quadrati e piano Huber, con e senza un vicino artificiale nella finestra del cielo.

| Configurazione | Media | Piano ai minimi quadrati | Piano Huber |
| --- | ---: | ---: | ---: |
| Cielo simmetrico | 62,74–70,22% | 62,74–70,22% | 64,20–69,61% |
| Cielo asimmetrico | 59,02–62,45% | 28,48–34,36% | 27,95–34,01% |
| Cielo asimmetrico con vicino | 0–0,53% | 0–0,09% | 0,80–1,15% |

La tabella riporta, tra le sei visite, il minimo e il massimo della quota di ritagli entro il 10% dal flusso iniettato. Nessun metodo raggiunge la soglia del 90% in alcuna visita. Con il vicino, il contributo diretto nell'apertura è +1,42% del bersaglio. Sottraendo la misura precedente all'iniezione, lo scarto mediano è comunque circa −110% per la media, +193% per il piano ai minimi quadrati e +74% per Huber. Il vicino altera soprattutto la stima del fondo in questa geometria.

Il risultato è riproducibile offline. Gli sfondi sono osservativi e le sorgenti iniettate sono sintetiche. Restano aperti il recupero su sorgenti reali con flusso indipendente, una geometria del cielo più rappresentativa e il test PixInsight nativo. Il protocollo non aggiunge rumore di fotoni alla sorgente. I ritagli della stessa visita possono restare correlati.
