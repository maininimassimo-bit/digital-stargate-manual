# BKL-051 F06 · Diagnostica bias storico QHY695A

I dieci bias da 1 ms del 14 ottobre e i dieci flat L-Pro da 2 s del 22 marzo hanno lo stesso identificatore camera e dichiarano gain 15, offset 132, lettura normale e binning 1×1. L'identificatore univoco non è incluso nel rapporto. La verifica rilegge gli XISF per impronta e decodifica le coppie congelate.

L'RMS equivalente per singolo frame, ricavato dalla varianza delle differenze, nel bias va da 18,962 a 19,348 ADU con mediana 18,976 ADU. Nei flat è da 362,195 a 362,518 ADU con mediana 362,308 ADU. Il rapporto tra i quadrati delle mediane è 0,274%. Le due serie distano 206 giorni. I risultati misurano il bias storico in ADU. L'applicabilità a marzo, il gain fisico e il rumore di lettura in elettroni restano da qualificare.

I due ricalcoli sugli originali in sola lettura su K: e sulle copie dei bias verificate su H: sono identici. La prova non modifica la candidata F06, non conclude la ripetibilità temporale dei flat e non avvia PixInsight.
