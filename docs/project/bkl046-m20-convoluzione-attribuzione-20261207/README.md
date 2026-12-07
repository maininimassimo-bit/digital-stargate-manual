# BKL-046 · Perdita di copertura M20 per visita e banda

L'audit riproduce il risultato con convoluzione ZTF normalizzata e verifica tutti i 128 sottoinsiemi dei sette vincoli di copertura del kernel. Mantiene sempre le maschere del confronto di partenza e la soglia di almeno 20 campioni validi su 25 per cella. Nei controfattuali l'omissione di un vincolo serve a misurare la copertura potenziale. Non calcola flussi con pixel precedentemente esclusi.

Senza i sette vincoli addizionali si contano 990 celle e 315 pixel SHASSA. Le sole tre maschere del kernel VPHAS+ ne lasciano 512 e 215. Le sole quattro maschere ZTF ne lasciano 224 e 127. Con tutti i vincoli restano 122 celle e 83 pixel, con 41, 14, 12 e 55 celle nei quadranti originali. La rimozione del vincolo della prima visita dà il maggiore recupero singolo dal caso con tutti i vincoli, a 154 celle e 101 pixel. Nessuno dei 127 sottoinsiemi non vuoti raggiunge la soglia prevista di 250 pixel SHASSA. Correggere una sola immagine o un solo rilievo, a parità di tutti gli altri vincoli, è insufficiente.

Il risultato riguarda il campione attuale e il bersaglio nominale di 5″. Le variazioni di copertura non sono un confronto fotometrico o scientifico del segnale diffuso. PSF_PIXEL e FILTER_COLOR restano aperti.

Riproduzione con `python -I -S -B attribuisci.py <radice-fonti> <scratch> <cartella-FITS-VPHAS> <riscontro-nuovo.json>`. I due avvii hanno prodotto SHA-256 31053789d1f9822dc0b73554aed502d0dd82dc38097cc726008f1adc2d3c4d30.