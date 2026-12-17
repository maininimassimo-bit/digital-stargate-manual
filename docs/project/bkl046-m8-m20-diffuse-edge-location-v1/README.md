# BKL-046 — Conservazione del fondo diffuso ai bordi di M8/M20

Su 27 coppie a scala unitaria sono state testate sette configurazioni a 2 ADU, per 189 iniezioni complessive. Il replay riproduce 108 confronti già pubblicati per i profili centrali. Offset e piano vengono stimati prima e dopo ogni iniezione. La verifica usa il flusso nell'apertura visibile e l'errore L2 sul supporto comune.

| Configurazione | Perdita mediana con offset | Perdita mediana con piano | Entro il 5% su flusso e forma |
| --- | ---: | ---: | ---: |
| Filamento centrale | 35,5% | 35,5% | 0/27 per modello |
| Filamento a sinistra | 25,2% | 63,5% | 0/27 per modello |
| Filamento in alto | 24,8% | 61,8% | 0/27 per modello |
| Filamento in un angolo | 18,9% | 62,6% | 0/27 per modello |
| Diffuso centrale | 50,6% | 50,6% | 0/27 per modello |
| Diffuso al bordo | 34,5% | 64,4% | 0/27 per modello |
| Diffuso in un angolo | 22,6% | 67,4% | 0/27 per modello |

Per il profilo diffuso in un angolo, sei coppie superano contemporaneamente entrambi i controlli a scacchiera e tutti e quattro i controlli sui bordi. Eppure il piano sottrae fra il 67,0% e il 67,6% del flusso iniettato in apertura in quelle sei coppie. I controlli di residuo non garantiscono la conservazione del segnale.

Posizione e orientamento variano insieme in parte delle configurazioni. Le prove condividono le pose e l'apertura si riduce ai bordi. Il risultato riguarda queste iniezioni e il loro supporto visibile. Restano aperte la verifica con riferimento ottico indipendente e la prova nativa su PixInsight. Zero chiusure scientifiche.
