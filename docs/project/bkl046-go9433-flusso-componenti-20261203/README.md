# BKL-046 · Fotometria congiunta delle coppie GO-9433 sotto saturazione

La stessa ePSF ACS/WFC F606W pre-SM4 è adattata a entrambe le stelle insieme a un fondo costante. I centri sono fissati dalle pose corte e dalla registrazione. Il fit usa la stessa configurazione di offset interi con DQ zero in entrambe le pose. Il supporto comprende i pixel entro sei pixel da almeno una stella. La variante delle sole ali esclude tutti i pixel a tre pixel o meno anche da una sola delle due stelle. I flussi sono corretti con la PAM al centro e confrontati dopo normalizzazione per l’esposizione. [Rilevazione sulle pose lunghe](../bkl046-go9433-coppie-saturazione-fisica-20261203/README.md)

Nei 15 casi con DQ 256 al centro della primaria, entrambi i fit producono stime positive per le due componenti. La tabella riporta il P90 dello scarto assoluto dalla posa corta. Il contrasto confronta il rapporto compagno/primaria nelle due pose.

| Supporto | Primaria | Compagno | Contrasto | Contrasti entro il 10% |
| --- | ---: | ---: | ---: | ---: |
| Tutti i pixel comuni con DQ zero | 12,64% | 4,31% | 11,32% | 10/15 |
| Sole ali comuni con DQ zero | 24,68% | 52,08% | 48,81% | 5/15 |

Il fit sul supporto comune stima il flusso del compagno entro il 10% in tutti e 15 i casi. Lo scarto mediano del contrasto è −8,57%. Nei 48 casi senza DQ 256 nei due nuclei, il P90 dello scarto del contrasto con tutti i pixel comuni è 9,05%. Il fit con le sole ali produce nove rifiuti in quei 48 casi. I tre casi al bordo restano nel rapporto padre.

Le 15 misure con saturazione appartengono a quattro coppie già risolte e più pose lunghe condividono la stessa posa corta. Lo studio misura la ripetibilità relativa sui controlli positivi, senza stabilire il flusso assoluto o la completezza. Il risultato lascia aperta la qualifica del contrasto e la prova nativa per SATURATION_BLEND/2. Nessun avvio PixInsight.

Le due esecuzioni hanno riprodotto il rapporto padre e prodotto un JSON identico. Passare a verifica.py la radice dell’archivio coordinatore, questa directory, il percorso dei pacchetti Astropy e NumPy e lo script ePSF fissato nel protocollo.