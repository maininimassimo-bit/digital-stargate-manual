# BKL-046 — Rilettura degli XISF nativi storici Float32 e Float64 v626

Sono stati ritrovati sullo storage fisico H: i due pacchetti storici SPCC e BackgroundNeutralization della build 1706. Sono state rilette le impronte di tutti i 33 più 40 file dai rispettivi archivi. I due XISF SPCC Float32 contengono 6.291.456 campioni, identici all'estrazione indipendente del blocco e agli export JSON dei canali.

Il lettore v606 ha verificato bit per bit i 1.152 campioni RGB dei sei XISF Float64 BackgroundNeutralization contro i pixel registrati nella ricevuta. I valori ricalcolati del fondo implicito sono 0,25 per wide_gray, upper_above e lower_below, e zero per upper_equal, upper_below e lower_equal. Gli originali rimangono nel loro archivio storico.

Il controllo riproduce la lettura del salvataggio della build 1706. La build 1719 e l'ammissione R4 per la nuova prova rimangono da osservare. PixInsight è rimasto chiuso.
