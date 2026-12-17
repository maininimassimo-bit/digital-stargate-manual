# BKL-046 · Risposta delle passabande con fit MUSE correlati

Il calcolo riproduce esattamente il confronto originario e sostituisce flussi e velocità con quelli misurati nei due scenari di covarianza spettrale. Usa le stesse curve, correzioni di velocità, quattro epoche HST e combinazioni per larghezza e convenzione delle lunghezze d’onda. Conserva la stessa apertura esclusa.

Dopo normalizzazione a Hα puro, il contributo differenziale delle righe [N II] tra DECam e HST varia da +0,84% a +6,44% con le assunzioni centrali, considerando entrambi i refit. Lo scarto rispetto al risultato centrale originario sulle stesse aperture ed epoche va da −0,130 a +0,027 punti percentuali. Includendo tutti gli scenari delle passabande, l’intervallo è +0,80%–+7,18%.

Il confronto isola la sensibilità del risultato ai valori centrali dei due refit. Non propaga la distribuzione congiunta dei flussi né qualifica PSF, scala fotometrica o fondo. Nessuna prova PixInsight è stata eseguita.

Per riprodurre usare verifica.py con il percorso delle dipendenze Python, la cartella del confronto precedente, la cartella con la curva DECam, la cartella del cubo ESO, la cartella delle esposizioni HST, il rapporto dei refit e un nuovo output. [Confronto precedente](../30dor-muse-righe-passabande-20261203/README.md) · [Refit MUSE](../30dor-muse-righe-covarianza-20261203/README.md)
