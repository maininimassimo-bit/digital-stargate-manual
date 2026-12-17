# BKL-046 · Integrazione del profilo sintetico sull’area del pixel CFA

Il test ripete l’iniezione sulle 32 stelle di verifica di IC 1805 sostituendo il valore al centro con l’integrale analitico del profilo sull’area di un pixel quadrato. Applica la stessa convenzione al riferimento ideale sulla griglia finale. Le pose, le maschere, i pesi, le larghezze dei kernel e le aperture coincidono con il test puntuale. Tutte le 1.536 combinazioni si appaiano senza cambiare supporto.

Per sigma 0,70 pixel e apertura di raggio 8 pixel, il 90° percentile dell’errore assoluto di flusso migliora con tutti e tre i metodi.

| Metodo | Campionamento puntuale | Integrale sul pixel | Riduzione con ricampionamento per stella, P2,5–P97,5 |
| --- | ---: | ---: | ---: |
| Bilineare | 6,55% | 4,12% | 2,09–3,02 punti percentuali |
| Deposito 1 px, filtrato | 5,91% | 3,79% | 1,83–2,70 punti percentuali |
| Deposito 0,7 px, filtrato | 5,34% | 3,35% | 1,69–2,58 punti percentuali |

Per sigma 1,40 pixel entrambe le rappresentazioni hanno errore inferiore allo 0,005% nello stesso criterio. Per sigma 2,40 pixel il percentile cresce di circa 0,016 punti percentuali con l’integrazione. Il rapporto conserva i risultati a raggio 6 e 8.

L’iniezione è effettuata dopo la calibrazione e prima del ricampionamento. L’integrale assume sensibilità uniforme nel pixel. Il ricampionamento di 2.048 gruppi mantiene insieme le finestre, le parità e le calibrazioni della stessa stella. Le stelle condividono le esposizioni e il risultato non misura la risposta effettiva del sensore né il rumore intrinseco. Nessuna prova PixInsight è stata eseguita.

Riproduzione con Python 3.12. Passare a verifica.py una cartella di uscita vuota, la radice O: delle evidenze, la directory dei pacchetti Python e quella delle DLL Visual C++ già presenti in PixInsight. Il codice verifica per SHA-256 il replay puntuale e la sua ricevuta.
