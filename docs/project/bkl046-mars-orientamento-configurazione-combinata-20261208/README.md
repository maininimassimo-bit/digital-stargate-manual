# Configurazione della sonda grafica da ricevute pubbliche R3

L'adattatore legge le quattro ricevute del lotto, ne verifica le impronte e prepara il frame di configurazione accettato dal ponte R3. Soggetto, trust e percorso dei claim sono vincolati. La directory dei claim deve essere nuova, su O: e legata allo stesso nonce. Il frame contiene solo materiale pubblico. L'adattatore non legge il blob DPAPI, non apre una prenotazione e non inizializza un processo grafico.

Il collaudo ha prodotto quattro ricevute di prova tramite i moduli DPAPI gia collaudati, con il token ordinario. La configurazione e stata accettata dal ponte R3 effettivo. Il medesimo nome con ricevuta alterata e una directory di claim estranea sono stati rifiutati. I 31 controlli di base e i tre controlli nuovi sono in collaudo.json. I moduli riusati sono inclusi nello ZIP verificato su H: e K:.

Questo riscontro qualifica il passaggio delle ricevute pubbliche alla sonda. Restano da collegare l'emittente ristretto in Sessione 0 e l'osservatore grafico nello stesso tentativo verificato.
