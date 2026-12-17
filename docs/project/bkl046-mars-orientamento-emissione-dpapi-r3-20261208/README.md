# Emissione di prova MARS/ZTF R3 con DPAPI

Il modulo del firmatario legge un descrittore vincolato da impronta e verifica integralmente i sei input prima di chiamare l'adattatore. Il descrittore lega il ruolo, il commento, il percorso locale del blob e la sua impronta. Il modulo apre la chiave DPAPI nell'identita del processo che lo ospita, dopo i controlli dell'adattatore.

Il collaudo ha girato in Sessione 2, con il token ordinario di DSG-Shared, un commento simulato e quattro chiavi effimere DPAPI CurrentUser. Il verificatore reale della sonda ha accettato tutte le ricevute pubblicate su O: senza richiedere ammissione. Il rapporto riporta 31 controlli, di cui sei nuovi. I blob di prova e le ricevute sono stati rimossi al termine.

Per la qualifica in Sessione 0 serve un chiamante SCM che fissi a monte ruolo, percorso e impronta e verifichi identita del token, ACL e protezione degli script caricati. Tale chiamante non e incluso in questo pacchetto. Nessun input di produzione o archivio di chiavi canoniche e stato usato.
