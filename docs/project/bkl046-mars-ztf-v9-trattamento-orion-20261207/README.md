# BKL-046 MARS/ZTF — rilettura indipendente del trattamento Orion

Il verificatore associa la copia finale al FITS codificato Orion, alla baseline SPFC e al modello MARS custoditi. Vincola la destinazione alla prenotazione e conserva tre identità distinte. Rilegge baseline e modello dagli handle originali senza consumare la verifica finale di custodia. Ricalcola la sottrazione del gradiente con la mediana superiore, verifica la rappresentazione Float32 e controlla la WCS su una griglia di 1.089 punti.

Il banco legge il FITS Orion effettivo e usa un modello e una copia trattata generati in laboratorio. Confronta 9.461.760 pixel, inclusi 8.813.808 campioni coperti. Respinge una baseline diversa, un FITS diverso, una destinazione occupata, la modifica di un solo pixel e una WCS spostata. Gli handle Windows impediscono la modifica degli XISF fino all'uscita del testimone. I dati del banco non costituiscono una misura di miglioramento scientifico.

Restano l'aggancio alla copia di lavoro del processo PixInsight effettivo, l'integrazione dell'host operativo, SCM, ARB, RQ e l'ammissione R4 per la prova scientifica. Nessun avvio PixInsight o chiusura scientifica.
