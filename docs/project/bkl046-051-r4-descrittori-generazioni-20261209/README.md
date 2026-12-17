# Descrittori R4 per la nuova generazione

Il candidato aggiorna i verificatori Node e l'osservatore Python affinché leggano `state-v2`. Ricalcola le impronte del manifest comune, del bootstrap R11 e del soggetto F06. Le verifiche Node rifiutano anche un `CURRENT.json` con hash corretto che indica il vecchio percorso.

Il collaudo Node costruisce il comando R11 e la richiesta dell'osservatore senza lanciarli. Usa firme effimere e identità NTFS fittizie. Il collaudo Python verifica entrambi gli ingressi su NTFS locale e prova il percorso dell'osservatore leggendo `CURRENT.json` sotto handle, con la classificazione dell'archivio sostituita nel solo test.

La bozza `CURRENT.proposto.json` è priva di firme e identificativi del nuovo registro. Le identità andranno lette dopo la creazione protetta degli oggetti di produzione. Le ricevute ARB e RQ e il mandato dovranno riferirsi alle impronte definitive. PixInsight è rimasto chiuso.
