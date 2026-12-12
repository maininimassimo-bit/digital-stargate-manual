# BKL-051 F06 · Riscontro QHY e ASCOM su DSG-Shared

L'inventario Plug and Play della VM non mostra corrispondenze QHY695A, incluse le periferiche non presenti. Non risultano associazioni a driver firmati compatibili nei dispositivi interrogati né pacchetti riconoscibili come QHY nell'output di pnputil. I tre ProgID del connettore QHY esaminato non espongono un CLSID nei registri macchina o utente, in entrambe le viste 32 e 64 bit.

I controlli separano i prerequisiti osservabili per l'acquisizione. Occorre rendere visibile la camera alla VM e qualificare il driver e il connettore ASCOM scelti prima della prova F06. La prenotazione R4 BKL-046 rimane trattenuta e senza ricevuta di rilascio. Il controllo non ha avviato PixInsight o un'installazione di driver.

Il rapporto è ripetibile e ha SHA-256 3739ec666cb809c418388029a27d7cb947ab0e04f8608102b86cb503ebf50348. Il codice e i rapporti sono conservati su K. La copia locale verificata è stata usata per l'esecuzione conforme alla policy PowerShell corrente.

- [Contratto ASCOM analizzato](../bkl051-f06-qhy695a-contratto-ascom-statico-20261204/README.md)
- [Verifica della firma del pacchetto x64](../bkl051-f06-qhy695a-pacchetto-x64-verificato-20261204/README.md)