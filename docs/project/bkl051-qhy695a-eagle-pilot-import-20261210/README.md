# Importazione del pilota QHY695A da Eagle

L'importatore riceve una cartella leggibile dalla VM con i soli FITS del pilota. Dopo aver completato e chiuso le acquisizioni su Eagle, fornire l'intervallo UTC della sessione, il passo delle esposizioni e lo SHA-256 del valore CAMERAID attestato con un'esposizione di controllo. Il programma usa il piano QHY695A e il validatore del pilota già pubblicati.

Il pilota al minimo richiede sei livelli di esposizione con due flat e due dark abbinati a ogni livello. Il programma usa i byte dei FITS per verificare la camera, la configurazione, i tempi, l'abbinamento delle immagini e il contenuto delle copie. L'originale su Eagle resta disponibile per il confronto.

I risultati sono esposti nelle due radici di archivio con il nome `BKL051-QHY695A-Pilota-<sha256 del manifest>`. Ogni cartella contiene i FITS e `pilota.zip` con il manifest e il riscontro. Una seconda esecuzione sullo stesso lotto verifica le copie esistenti prima di riutilizzarle. Un archivio incongruente interrompe l'esecuzione e conserva la copia contestata. In caso di interruzione, le directory di lavoro con prefisso `.qhy695a-pilot-` restano ispezionabili.

Per eseguire il programma usare il runtime Python verificato di DSG-Shared con Astropy e NumPy. Il comando `importa.py --help` riporta i parametri. Il rapporto di collaudo indica separatamente i FITS sintetici e le verifiche di accessibilità delle radici fisiche. Il lotto reale sarà valutato quando la VM potrà leggere i file acquisiti da Eagle.
