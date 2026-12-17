# BKL-046 — indici della griglia MUSE A826

Nel pacchetto ufficiale Debian amd64 MUSE 2.8.7, il plugin muse_scipost.so dichiara libmuse.so.43. Il pacchetto contiene la libreria libmuse.so.43.2.2, con SHA-256 0e2e6a2768616cac5e30cef0a31507a05915e56bdaaa88dbb96a1e4be8a67a57. Il disassemblaggio lega il costruttore interno al simbolo esportato muse_pixgrid_create. Il costruttore moltiplica le tre dimensioni nel primo argomento, passa 8 nel secondo e risolve la destinazione della chiamata a cpl_calloc tramite la PLT e la rilocazione associata. [Pacchetto Debian](https://deb.debian.org/debian/pool/main/c/cpl-plugin-muse/cpl-plugin-muse_2.8.7%2Bdfsg-3_amd64.deb)

Per il binario distribuito, si applica quindi la stima con indici da 8 byte. Alle dimensioni storiche, la mappa densa vale 2.987.950.896–2.997.346.968 byte. Se tutte le righe conteggiate a monte sono ancora in memoria, la somma esplicita attribuita a tabella, mappa densa e tre piani del cubo vale 15,67–15,69 GiB. La somma supera di 8,17–8,19 GiB i 7680 MiB di RAM del guest. La stima usa la geometria storica e omette allocazioni opzionali, overhead e memoria del guest.

L'analisi è statica e riguarda le copie del pacchetto e dei binari verificate per impronta. La libreria mappata dal processo in corso, la memoria residente, il picco di swap, la durata e l'esito scientifico richiedono riscontri d'esecuzione.

Per riprodurre, salvare il pacchetto come cpl-plugin-muse.deb, affiancargli la wheel Windows amd64 di Capstone 5.0.6 e fornire il riscontro JSON del dimensionamento precedente come secondo argomento. Eseguire python -I -S -B verifica.py DIRECTORY_DEI_PACCHETTI RAPPORTO_PRECEDENTE.json. Il verificatore controlla tutte le impronte prima di usare i dati. Due esecuzioni hanno prodotto lo stesso JSON archiviato, SHA-256 bed21bd5adb97289a478510c90c97a60e04753ba47092046bdc4dccdeb1c91ba. [Wheel Capstone](https://pypi.org/project/capstone/5.0.6/#files)

[Rapporto precedente per il replay](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/1c768818ad0127d499417e0c7827aa4d1b28e8b8/docs/project/bkl046-a826-scipost-griglia-memoria-20261206/riscontro.json)
