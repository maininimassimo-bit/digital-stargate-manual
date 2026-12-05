# BKL-051 FLAT04 · Verifica dei membri con nomi opachi

Il controllo ha letto le intestazioni di 13.684 membri delle 171 raccolte ZIP, compresi quelli senza un'estensione riconoscibile. Una firma ZIP ha reso visibili quattro occorrenze con nome opaco. La scansione ha aperto 757 contenitori annidati distinti, compresi quelli raggiunti tramite i membri a nome opaco. Il parser verifica la firma PE, il tipo DLL e, quando disponibile, il nome nella tabella delle esportazioni. Le 15 DLL installate nella VM corrente hanno tutte restituito il nome atteso come controllo del parser.

Sono emerse tre occorrenze byte per byte identiche di rpds.dll, estranee alle 15 DLL cercate. Nessuna DLL osservata coincide con i nomi di esportazione o con le impronte delle 15 copie correnti. Il controllo positivo ha ritrovato gli SHA-256 già fissati di PixInsight 1706 e Python 3.12.14, rispettivamente in 11 e 127 occorrenze. I conteggi comprendono copie dello stesso binario.

La ricerca usa una soglia di 16 KiB per sondare i membri, salvo gli archivi riconoscibili per estensione, e limita la lettura completa a 256 MiB e a sei livelli. I membri sotto soglia e i formati di installer diversi da ZIP restano fuori dal confronto. Le copie correnti servono da controlli e non attestano le DLL storiche. Nessun programma storico è stato caricato o avviato.
