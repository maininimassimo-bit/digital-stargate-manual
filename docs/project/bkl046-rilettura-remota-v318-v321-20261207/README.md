# BKL-046 · Ricostruzione remota dei rendiconti v318–v321

Due esecuzioni sono partite da directory vuote su DSG-Shared. Hanno recuperato manifesti, sorgenti, verificatori e risultati a partire da commit GitHub fissati. Per i 42 oggetti distinti, pari a 5.752.557 byte, sono state verificate le dimensioni, le impronte Git e gli SHA-256. I quattro verificatori sono poi stati eseguiti sugli ingressi scaricati. Gli otto file ricostruiti, quattro file di conoscenza e quattro rendiconti, coincidono byte per byte con quelli pubblicati.

I collegamenti fra rendiconto e conoscenza, e fra versioni consecutive, sono stati risolti sui byte remoti. La coppia v317 è il punto di partenza verificato per impronta. La ricostruzione copre questa catena di addenda e le loro dipendenze dichiarate. Non dimostra il recupero interamente remoto della capsula v571 né la baseline finale. Non sono stati modificati publisher, esiti o criteri Owner.

Riproduzione con `python -I -S -B rileggi.py <directory-nuova> <rapporto>` e GitHub CLI autenticato alla destinazione. Entrambe le esecuzioni danno SHA-256 d8eaacf301767c7038edd58492d8854b87e1a83fe99eb2c92799dcf47254512e.