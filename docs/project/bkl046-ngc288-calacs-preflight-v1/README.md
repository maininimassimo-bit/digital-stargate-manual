# BKL-046 — Preparazione del confronto CALACS su NGC288

Le pose j9l9abyoq e j9l9ada9q sono ingressi ACS/WFC a pieno campo da 10 s. Per ciascuna sono predisposti due ingressi separati. La variante archive-switches è identica al RAW scaricato. La variante driz-omit modifica unicamente la scheda DRIZCORR da PERFORM a OMIT. I 15 percorsi jref di ciascun RAW coincidono già con quelli del FLC corrispondente. Tutte le estensioni FITS conservano gli stessi byte.

La release pubblica HSTCAL 3.2.0 dichiara CALACS 10.4.1 (08-Aug-2025), lo stesso valore CAL_VER dei FLC. La coincidenza della stringa non prova l'identità del binario storico.

Per eseguire il confronto, verificare i 18 riferimenti del manifest precedente, associare jref alla loro directory, verificare la versione del binario e lanciare calacs.e sul singolo RAW dalla rispettiva directory di lavoro, senza file ASN e senza invocare AstroDrizzle. Conservare FLT, FLC, trailer, log, impronte e codice di uscita. Confrontare il bit DQ 4096 alle 24 coordinate già pubblicate, allineando le estensioni per CCDCHIP e le coordinate tramite le traslazioni FITS. Se il bit compare in uno dei prodotti CALACS, il suo primo stadio resta da isolare. Se manca in entrambi, l'esito è circoscritto alla configurazione riprodotta e indirizza il successivo confronto con i passaggi di archivio. In entrambi i casi la fotometria richiede una verifica separata.

- [Manuale STScI](https://hst-docs.stsci.edu/acsdhb/chapter-3-acs-calibration-pipeline/3-5-manual-recalibration-of-acs-data)
- [Versione dichiarata nel sorgente HSTCAL 3.2.0](https://github.com/spacetelescope/hstcal/blob/7b0dce9665e2d5aebdb37f7c304a892f79c56179/pkg/acs/include/acsversion.h)
