# BKL-051 F06 · Dalla verifica header alla misura sui pixel

misura.py riceve una radice di originali, il piano, il manifesto delle sessioni e le due impronte SHA-256 confermate. Verifica gli header prima di leggere i pixel. Apre poi soltanto XISF non compressi a un piano UInt16 little-endian e a geometria 2752 × 2160. La dimensione dell'allegato deve coincidere con quella attesa, senza byte successivi. Rilegge l'identita del file e verifica le impronte del contenitore e dell'header. Rifiuta anche pixel identici fra originali dichiarati distinti, compreso il caso di header diversi.

Oltre ai dati del controllo header, il piano indica fitIndices e ciascun originale reca fileSha256. Gli argomenti sono --root, --plan, --plan-sha256, --sessions, --sessions-sha256 e --out. La misura registra le impronte effettive e lascia lo stato scientifico non qualificato. Il chiamante verifica attraverso la revisione l'identita della camera, la sorgente di illuminazione e la provenienza delle impronte.

Il collaudo ha prodotto e misurato 24 XISF sintetici a dimensione piena. Le due sessioni hanno recuperato rispettivamente 1,5982 e 1,6000 ADU/elettrone rispetto a 1,600 impostato. Una modifica dei pixel ha provocato il rifiuto prima del rapporto. Il riuso dello stesso contenuto con un header diverso e impronta integrale aggiornata e stato respinto separatamente.

Restano da misurare gli originali della camera fisica e da verificare stabilita e incertezza empiriche. Nessuna prova PixInsight.
