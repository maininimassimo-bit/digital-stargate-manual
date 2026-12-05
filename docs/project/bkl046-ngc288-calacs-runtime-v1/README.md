# BKL-046 — Runtime CALACS su DSG-Shared

Debian 12 x86-64 è stato avviato dentro DSG-Shared con QEMU portatile in emulazione software. Nessuna funzionalità Windows è stata attivata. Il guest riceve i riferimenti e i RAW tramite un disco ISO in sola lettura, con SHA-256 controllate prima di eseguire il programma. L'infrastruttura usa un overlay e un disco di risultati dedicati su O:.

Il primo tentativo si è fermato prima dell'installazione di CALACS perché l'immagine Debian minimale non include bzip2. Il secondo tentativo ha estratto micromamba sul sistema di preparazione, ha installato nel guest i 26 build attesi e ha avviato CALACS sul primo RAW. La versione dichiarata è 10.4.1 (08-Aug-2025). Il SHA-256 di calacs.e coincide con l'eseguibile estratto indipendentemente dal pacchetto HSTCAL verificato. L'identità del binario storico MAST rimane da determinare.

La cartella di custodia su H: contiene il lock e i 26 pacchetti verificati. Il profilo offline è predisposto, mentre il secondo avvio ha risolto l'ambiente tramite conda-forge. I risultati FITS e le misure sul bit 4096 richiedono il completamento del confronto. Questo riscontro riguarda la disponibilità del runtime e l'avvio della prova.

- [HSTCAL](https://github.com/spacetelescope/hstcal)
- [Pacchetti HSTCAL di conda-forge](https://anaconda.org/channels/conda-forge/packages/hstcal/files)
- [Distribuzioni QEMU per Windows](https://www.qemu.org/download/)
