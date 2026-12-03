# BKL-046 · Ingressi congelati per la prova CFA proiettiva

Il pacchetto contiene 72 casi da valutare, incrociando quattro pattern Bayer, due geometrie, tre configurazioni di kernel e tre scene. Il confronto usa Square, Variable15 diretto e Variable15 LUT, a scala 2. Le scene includono un livello costante per colore, lo stesso quadro con un singolo impulso blu e un gradiente spaziale noto per esposizione. L’impulso blu estende il controllo cromatico introdotto dal banco storico.

È stata verificata la corrispondenza tra pattern, coordinate dell’impulso, matrici e file XDRZ. Due generazioni producono lo stesso ZIP da 148 file, riletto integralmente con controllo delle impronte. I riferimenti nei sidecar sono relativi per la custodia. Per un avvio reale servono il legame revisionato con i percorsi assoluti, il riferimento Square per scala e origine, le revisioni e l’ammissione R4. Nessuna prova della risposta numerica di Variable15 o simulazione del rumore osservativo è attribuita a questo pacchetto.

Per riprodurre usare verifica.py con protocollo.json e un nuovo percorso ZIP. [Ricevuta nativa storica](../variable15-copertura-nativa-20261203/README.md) · [Controllo Square proiettivo](../cfa-fondo-square-proiettivo-20261203/README.md)
