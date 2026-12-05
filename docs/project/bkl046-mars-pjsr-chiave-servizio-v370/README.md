# BKL-046 · Custodia DPAPI della chiave del broker v370

La candidata vincola la chiave Ed25519 al token Windows effettivo, all'host e all'impronta della chiave pubblica. Il protettore DPAPI usa CurrentUser senza prompt. La chiave privata attraversa soltanto le pipe ereditate degli helper locali in fase di sigillatura o recupero. Non viene inviata al launcher, scritta in chiaro su disco o inclusa nel riscontro. [Protezione DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata)

Due collaudi con chiavi temporanee hanno recuperato la chiave tramite nuovi helper e verificato la firma. Hanno respinto un SID di token difforme, un blob alterato anche con una nuova impronta e un contesto legato a una diversa chiave pubblica. L'identità effettiva del servizio e il funzionamento del runtime con quel token restano da qualificare. Il registro R4 canonico è rimasto invariato e PixInsight è rimasto chiuso.
