# BKL-046 · Iniezione di flusso CFA prima del ricampionamento

Il test riproduce il risultato di riferimento dai raw di IC 1805. Aggiunge un profilo gaussiano di picco 500 ADU sui campioni CFA calibrati di ogni posa, prima di applicare i tre metodi di ricostruzione. Usa 32 stelle escluse dalla scelta dei kernel. Le maschere, i pesi, la registrazione e le larghezze ricavate da M8–M20 sono identici tra immagini con e senza iniezione. La differenza fra le due ricostruzioni isola il contributo iniettato.

Per ogni larghezza e apertura sono disponibili 256 casi, da quattro parità CFA e due calibrazioni. I rapporti usano lo stesso supporto comune e lo stesso anello del fondo, fra 9 e 13 pixel. Il riferimento è il profilo ideale campionato puntualmente sulla griglia nativa. La tabella riporta il 5°–95° percentile percentuale per un’apertura di raggio 8 pixel.

| Sigma del profilo | Bilineare | Deposito 1 px filtrato | Deposito 0,7 px filtrato |
| --- | ---: | ---: | ---: |
| 0,70 px | 93,55–106,66% | 94,09–105,92% | 94,73–105,41% |
| 1,40 px | 99,995–100,005% | 99,995–100,004% | 99,996–100,004% |
| 2,40 px | 99,67–99,71% | 99,67–99,70% | 99,65–99,69% |

Il profilo più stretto ha una mediana prossima al 100% in tutti e tre i metodi, pur mostrando una dispersione rilevante tra casi. Per sigma 2,40 px, la mediana al raggio 6 è circa il 98,2% e migliora al raggio 8. Il test condiziona il risultato a validità e pesi fissati. Usa un profilo puntualmente campionato e dati calibrati con i limiti già registrati per IC 1805. Restano da verificare la risposta integrata del pixel, i cambi di maschera al variare del segnale, la calibrazione assoluta e il confronto con PixInsight.

Riproduzione con Python 3.12. Passare a verifica.py una cartella di uscita vuota, la radice O: dei rapporti congelati, la directory dei pacchetti Python e il percorso delle DLL Visual C++ già presenti in PixInsight. Il codice non avvia PixInsight.
