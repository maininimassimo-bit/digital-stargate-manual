# BKL-046 · Combinazione locale delle tre pose RAW di M51

Per ognuna delle 58 stelle comuni si traslano i tre ritagli sulla stessa griglia centrata sul centroide verde Gaia già verificato. Si interpolano separatamente le parità rosse e blu e si combinano a peso uguale i ritagli prima di misurare il flusso. L'apertura ha raggio 6 pixel, il fondo usa l'anello 9–13 pixel. La catena riproduce byte per byte il rapporto RAW diretto. I controlli sintetici verificano la traslazione frazionaria su entrambe le parità e il colore noto di un'apertura.

Lo zero di ciascuna combinazione è stimato sulle 29 stelle di stima già fissate. I P90 sono valutati sulle altre 29 rispetto al riferimento Gaia XP pesato con la curva di laboratorio EOS 6D.

| Pose combinate | P90 sulle stelle di verifica (mag) |
| --- | ---: |
| 1 | 0,0730 |
| 2 | 0,0686 |
| 3 | 0,1002 |
| 1 + 2 | 0,0496 |
| 1 + 3 | 0,0698 |
| 2 + 3 | 0,0567 |
| 1 + 2 + 3 | 0,0431 |

Nei 4.096 ricampionamenti appaiati per stella, l'intervallo centrale al 90% della differenza fra tre pose e una posa resta inferiore a zero per ciascuna delle tre pose. Rispetto alla migliore coppia osservata, 1 + 2, l'intervallo va da −0,0125 a +0,0092 mag. La prova usa traslazioni locali indipendenti per stella. Rimangono da verificare la registrazione e la copertura sull'intera immagine, la combinazione nativa e il trasferimento ad altre acquisizioni della stessa configurazione. Zero avvii di PixInsight e zero chiusure scientifiche.

Il replay richiede `--sources`, `--packages`, `--vc` e un nuovo `--output`. Verifica il codice e i prodotti delle analisi precedenti e rilegge i tre CR2 originali.
