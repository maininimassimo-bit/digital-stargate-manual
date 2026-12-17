# BKL-046 MARS · Verifica della cartella temporanea sul K: fisico

Su DSG-Shared, un processo Qt distinto ha risolto `GetTempPathW` nella cartella di prova sul K: fisico via SMB. Ha scritto e riletto 80 MiB, pari al limite di un singolo XISF nel piano. La pubblicazione mediante link NTFS ha conservato identità e SHA-256 del file. Una seconda pubblicazione con lo stesso nome è stata respinta. La cartella di prova è stata rimossa.

Il test usa lo stesso accesso Windows disponibile nella sessione attuale. Fornisce una base per collocare sul K: fisico i temporanei del launcher e conservare su O: gli output del tentativo. L'effettiva risoluzione di TEMP da PixInsight e il picco di lavoro restano da verificare dopo l'ammissione R4. Nessuna modifica alle mappature o al coordinatore e nessun avvio PixInsight. [Riscontro di capacità su O:](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/0933f0feb6a99b912db01f2e35ace026f0455c1f)
