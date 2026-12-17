# BKL-046 — NGC288, input per la ricalibrazione ACS

Acquisiti da MAST i due RAW da 10 s (j9l9abyoq e j9l9ada9q) e da CRDS i 18 file distinti indicati nei rispettivi header FLC. Il manifest conserva URL, lunghezze, impronte, contesti CRDS e associazione esatta fra esposizioni e riferimenti.

La rilettura da H: ha verificato SHA-256 dei 20 FITS e riprodotto tutte le 24 misure. Alle coordinate riportate, il DQ RAW è un piano costante a zero e il DQ FLC vale 4096. Il confronto circoscrive la comparsa del bit alla catena successiva al RAW. Rimangono da identificare tramite ricalibrazione la fase della prima scrittura e l'effetto sulla fotometria. Nessuna chiusura scientifica.

ZIP di custodia su H: SHA-256 e26b9c86dab0a52d6fed5bb9b7c2bd67bced925ddac4bafcb76d05d669aeb782, 2.003.952.960 byte di FITS. Il verificatore dipende anche dai due FLC custoditi nel riscontro di saturazione precedente, identificati per hash nel manifest.

Per la prova di isolamento occorrono calacs 10.4.1 in un ambiente supportato, copie separate delle due esposizioni, riferimenti storici esatti e confronto degli output e dei trailer prima della fase di drizzling. Conservare i RAW originali. Il protocollo di ricalibrazione manuale è documentato da STScI.

[STScI — Manual Recalibration of ACS Data](https://hst-docs.stsci.edu/acsdhb/chapter-3-acs-calibration-pipeline/3-5-manual-recalibration-of-acs-data)
