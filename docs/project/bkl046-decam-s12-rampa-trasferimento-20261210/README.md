# BKL-046 · trasferimento della rampa DECam S12 tra notti

I due fit usano ciascuno otto pose di una notte. Misurano la
previsione sulle otto pose dell'altra notte, su 10.752 blocchi
centrali comuni per amplificatore. Il livello centrale osservato
della posa di verifica è fornito a tutti i modelli.

| Modello | P95 di errore assoluto in frazione del livello |
|---|---:|
| Livello spazialmente costante | 0,872–1,031% |
| Solo guadagno spaziale | 0,094–0,266% |
| Offset e guadagno | 0,095–0,358% |
| Guadagno e termine temporale | 0,096–0,373% |
| Offset, guadagno e termine temporale | 0,098–0,351% |

Il solo guadagno dà un P95 più basso di offset e guadagno in 20 dei
32 confronti posa-amplificatore. È migliore del modello con tutti e
tre i termini in tutti e 32. Le valutazioni condividono due notti e
due amplificatori.

Il livello e il tempo trascorso sono fortemente anticorrelati
(Pearson da −0,993 a −0,990). Includere il termine temporale
alza il numero di condizionamento da 3,37–3,40 a 37,98–44,15.
L'offset stimato cambia di 17,9–20,7 ADU RMS aggiungendo quel
termine. La differenza fra gli offset delle due notti passa da
2,3–2,4 a 26,1–26,8 ADU RMS. Per attribuire un effetto fisico al
livello occorre una sequenza intercalata o invertita, con stabilità
del campo controllata.

Le due esecuzioni riproducono il controllo v452 e danno lo stesso
rapporto dai FITS su H: e sul K: fisico. Gli estratti condividono
il limite d'integrità v452, con DATASUM valido e CHECKSUM combinato
difforme. Il file di conoscenza v453 e il rendiconto conservano
aperti tutti i 25 assi. Nessuna prova PixInsight.

Per riprodurre, conservare come directory sorella il controllo
v452 e usare `misura.py` con la directory degli estratti e un
nuovo percorso di uscita JSON.
