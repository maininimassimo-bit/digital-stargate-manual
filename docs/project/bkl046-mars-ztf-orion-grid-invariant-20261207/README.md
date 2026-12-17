# BKL-046 — Controlli subpixel della griglia Orion

Il candidato PJSR Orion prevede l'applicazione del modello sulla griglia dell'immagine originale. L'applicazione confronta i campioni attesi a precisione Float32 e richiede una verifica distinta della WCS. Il banco esegue il verificatore Python XISF congelato, usando il FITS Orion archiviato, un modello di fondo sintetico e XISF generati dalla fixture.

Il controllo nominale verifica 9.461.760 campioni e confronta la WCS su 1.089 punti. Viene accettato anche un controllo con gli stessi pixel e scarto massimo della WCS di circa 1,01 × 10⁻⁷ secondi d'arco, entro la tolleranza del banco di 10⁻⁶ secondi d'arco.

Lo spostamento iniettato di 0,025 pixel a 247,5 gradi altera 1.024 campioni di una regione con supporto completo. Sia il ricampionamento bilineare sia quello cubico vengono respinti dal controllo dei pixel, con e senza la variazione WCS abbinata. La stessa variazione limitata alla WCS, con i valori dei pixel invariati, viene respinta dal controllo geometrico.

Questi esiti verificano la separazione fra la tolleranza del validatore di griglia e la sensibilità fotometrica ad allineamenti perturbati in replica. La tolleranza WCS è quella della fixture. La prova non qualifica i parametri nativi di PixInsight o un limite di accettazione scientifica. Nessuna ammissione canonica e nessuna prova PixInsight.

Per riprodurre da DSG-Shared, eseguire misura.py con Python 3.12 e il percorso di uscita. Il programma verifica per impronta il FITS, la ricevuta, l'interpolatore offline, il candidato PJSR e il verificatore XISF. Due esecuzioni hanno prodotto gli stessi byte. [Sensibilità fotometrica agli interpolatori](../bkl046-mars-ztf-interpolation-fixed-dq-20261207/riscontro.json)
