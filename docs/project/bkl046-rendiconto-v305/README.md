# BKL-046 · Rendiconto v305

Il rendiconto collega il test riprodotto con pesi di rumore agli assi sulla diversità subpixel e sui pesi delle esposizioni. Sullo stesso supporto il numero di posizioni con un rapporto tra valori singolari di almeno 0,1 scende da 122 a 102 su 247. Tutte le posizioni superano la soglia quando la geometria è ideale e si mantengono gli stessi pesi. Restano da verificare la propagazione dell'incertezza di registrazione e i prodotti CFA nativi a scala comune.

Restano aperti 25 assi scientifici in sette famiglie e 19 criteri Owner. Il costruttore verifica le impronte delle tre fonti e inverte l'incremento per controllare che il resto del rendiconto sia identico al v304.

Per riprodurre, salvare in fonti/<chiave>.json i file elencati in fonti.json sotto docs/project, usando i commit indicati. Eseguire consolida.py con la cartella del pacchetto e una cartella di destinazione inesistente.
