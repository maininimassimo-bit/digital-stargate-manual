# BKL-046 · Spazio liberato su O: attraverso compressione NTFS

Su DSG-Shared sono state compresse in sede 20 repliche storiche FITS. Prima di ogni compressione è stato verificato un distinto file di riferimento con identico SHA-256. Dopo la compressione sono stati riverificati l'identità NTFS, la dimensione, la data di modifica e l'impronta. Una seconda lettura delle 20 repliche ha confermato le impronte e l'attributo di compressione. I riferimenti non sono stati modificati.

Lo spazio libero è salito da 951.934.976 a 1.536.950.272 byte, pari a circa 1,43 GiB. La somma dei blocchi recuperati sui singoli file è 588.918.144 byte. Il minimo documentato per gli artefatti tracciati MARS/ZTF v9 è 698.503.168 byte e lascia circa 800 MiB di margine misurato. Il picco di scrittura durante lo startup e la prova scientifica resta da misurare. La capacità va ricontrollata prima dell'ammissione.

Non sono stati spostati o eliminati file. Il registro e i piani non sono stati modificati. PixInsight è rimasto chiuso. L'inventario generale del volume rimane locale. Il pacchetto contiene solo l'intento, le ricevute delle 20 repliche e il riscontro di capacità.

Verifica sola lettura dopo estrazione su DSG-Shared:

    python -I -S -B verifica.py . riscontro-ripetizione.json