# BKL-046 | Risposta fotometrica delle PSF stimate da stelle isolate

La prova ricongiunge 287 timbri di 29 coppie M20 e le 142 misure di ripetibilità già pubblicate. La larghezza PSF stimata dai donatori dell'intera visita o dai cinque più vicini alla coppia è congelata. Il nuovo confronto riusa lo stesso zero scalare ricavato da stelle isolate per tutti i modelli, senza rifit sulle coppie. I residui nominali per il membro debole sono ricostruiti esattamente contro il catalogo PS1 r.

| Separazione | Coppie | Scarto assoluto PS1, variazione mediana con donatori globali | Con donatori locali | Coppie con scarto e ripetibilità entrambi migliorati, globale / locale |
| --- | ---: | ---: | ---: | ---: |
| 2–3″ | 7 | +0,0007 mag | +0,0007 mag | 0 / 0 |
| 3–4,5″ | 7 | +0,0008 mag | −0,0008 mag | 2 / 3 |
| 4,5–6″ | 15 | +0,0568 mag | +0,0515 mag | 0 / 1 |

Il residuo RMS mediano del timbro migliora per tutte le 29 coppie in entrambi i modelli. Nella fascia 4,5–6″, solo tre coppie su 15 migliorano lo scarto PS1 per ciascun modello con lo zero nominale. L'aumento mediano resta in tutte le rianalisi che omettono a turno uno dei cinque blocchi di visite. Con una traslazione comune di −0,05 mag, il peggioramento mediano globale scende a +0,0028 mag e quello locale cambia segno a −0,0072 mag. La dipendenza dallo zero è esplicita. Il confronto non costituisce una stima del flusso fisico assoluto o del contrasto dei due componenti dopo la variazione della PSF.

Per riprodurre, eseguire misura.py con Python -I -S -B passando le directory M20-Coppie-PS1-PSF-Donatori, M20-Coppie-PS1-Contrasto-Fotometrico, M20-Coppie-PS1-Osservate e un percorso JSON assente. Le tre fonti sono fissate per SHA-256. Nessuna prova nativa. [Cataloghi Pan-STARRS](https://catalogs.mast.stsci.edu/docs/panstarrs.html)
