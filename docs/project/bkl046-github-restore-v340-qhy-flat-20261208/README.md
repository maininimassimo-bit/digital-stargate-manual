# BKL-046 · Ripristino GitHub di tre incrementi

La prova recupera da GitHub 23 oggetti distinti, corrispondenti a 24 percorsi locali. Parte da una nuova directory e rilegge i file ai commit specificati nel manifesto. Include sette dipendenze del rendiconto v340, con SHA-256 e identificatore Git confrontati con i pin originari. Un rapporto è condiviso fra la prova flat e il rendiconto.

La nuova copia ha rigenerato byte per byte rendiconto v340, conoscenza v340, risultato del trasferimento della varianza dei flat ASI2600MC e collaudo QHY695A della cronologia FITS. La riproduzione QHY riesegue tre rifiuti e tre casi validi su FITS sintetici. Per i calcoli è stato riutilizzato il runtime scientifico installato su DSG-Shared. La verifica riguarda i tre incrementi e le dipendenze esplicite nel manifesto. Il ripristino integrale della baseline e degli archivi storici resta aperto.

Con GitHub CLI disponibile, usare una nuova destinazione e poi indicarla al verificatore.

    .\scarica.ps1 -Destination .\nuova-copia
    python -I -S -B verifica.py .\nuova-copia O:\BKL046-ACS-WFC-runtime-7.2.0 .\replica

L'archivio H/K contiene anche tutti i blob recuperati. Il verificatore può quindi rieseguire la prova sull'archivio estratto senza un'altra richiesta a GitHub.
