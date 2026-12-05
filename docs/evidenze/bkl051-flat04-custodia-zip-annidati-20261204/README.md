# BKL-051 FLAT04 · Verifica degli archivi ZIP annidati

Sono state riesaminate 171 raccolte ZIP su K, in sola lettura. Il controllo ha letto 2.711 occorrenze con estensione compatibile e aperto 754 archivi annidati distinti, eliminando i duplicati dopo aver verificato il loro SHA-256. Sono stati controllati 44.426 membri e letti 756 manifest candidati. Le due repliche producono lo stesso SHA-256.

Nessun membro annidato o manifest esaminato identifica una delle 15 DLL cercate. Un manifest è rimasto fuori dai limiti di lettura. Otto membri con suffisso ZIP non sono apribili come archivi completi. Quattro contengono una firma ZIP e misurano 255–257 byte. La ricerca usa estensioni, nomi e manifest; i blob senza nome riconoscibile e gli installer in altri formati restano fuori da questa verifica.

Quattro membri di primo livello con estensione EXE hanno la stessa dimensione dell'eseguibile PixInsight 1706. Le loro impronte sono diverse. Il controllo positivo sul membro storico a nome opaco restituisce l'impronta attesa per l'eseguibile. La distribuzione completa e le DLL storiche restano da reperire o attestare. Nessun programma storico è stato caricato o avviato.
