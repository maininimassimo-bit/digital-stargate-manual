# Firma delle ricevute MARS/ZTF R3

Il modulo firma solo il corpo prodotto dal preparatore per il ruolo indicato nella policy protetta. Verifica prima le impronte, il ruolo, i predecessori firmati e le finestre richieste dal ruolo. Convalida il tipo della chiave e confronta la corrispondente chiave pubblica con quella del ruolo prima della firma. La prova usa esclusivamente chiavi effimere.

Il chiamante SCM dovra ricavare ruolo e impronta di policy dalla sua configurazione protetta. Dovra acquisire l'attestazione autentica del titolare e custodire la chiave privata nella propria identita di servizio. Il modulo non installa o avvia servizi, non legge archivi DPAPI e non implementa persistenza o emissione unica. L'adattatore SCM, la qualifica combinata in Sessione 0 e le revisioni di produzione rimangono necessarie.

collaudo.json riporta 18 casi, di cui sei nuovi. I quattro corpi firmati di prova coincidono con quelli gia consumati dal verificatore della sonda. Policy alterata, ruolo errato, finestra di deployment difforme e firma ARB alterata sono respinti prima di accedere alla chiave.
