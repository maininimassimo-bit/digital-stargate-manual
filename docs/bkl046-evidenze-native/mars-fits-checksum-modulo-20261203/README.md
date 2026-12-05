# BKL-046 · Checksum nell'esportazione FITS

Nelle tre unità del modulo FITS pubblico fissate alla revisione 64fd7fb non risultano opzioni o chiamate di scrittura esplicita per CHECKSUM e DATASUM. Nel modulo installato sulla VM compaiono i nomi delle due card, ma nessuna delle opzioni riconosciute nella scansione testuale le riguarda. La corrispondenza della build installata con quella revisione sorgente resta da stabilire. [Sorgenti Pleiades Astrophoto](https://gitlab.com/pixinsight/PCL/-/tree/64fd7fb2693f6e9987f44723cae85dd7287f7437/src/modules/file-formats/FITS)

L'esportatore candidato rimuove le card ereditate prima di scrivere il FITS. La qualifica deve quindi leggere le card effettive dal file nativo, convalidarle entrambe e mantenere il rifiuto del verificatore in caso di assenza o errore. L'audit statico non attesta il comportamento nativo. [Routine checksum CFITSIO](https://heasarc.gsfc.nasa.gov/docs/software/fitsio/c/c_user/node50.html)
