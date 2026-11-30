# BKL-046 — Preflight offline di IGAPS v6 su DSG-Shared

Il test ricostruisce il kit dai quattro blocchi pubblicati nel commit ff90e464db013bfe8ab02ea8ffb09f25b746b071. Ogni blocco e lo ZIP completo sono verificati. Il contenuto coincide con le due copie su H: e K:. Il manifesto del soggetto IGAPS v6 lega i 532 piani e la verifica ricalcola le 3.990 varianze. Il rapporto coincide byte per byte con il calcolo indipendente già registrato.

I 57 file della candidata sono riletti dallo ZIP e confrontati con il manifesto. Con il Node installato il generatore produce due volte gli stessi byte. Si verifica la sintassi JavaScript senza eseguire gli artefatti, e si controlla il rifiuto di un modulo alterato, di un soggetto diverso e di una directory di prova incoerente. Il file PixInsight installato coincide con l'impronta richiesta dal padre. La build 1719 è ancora un controllo a runtime dello script.

Restano le firme effettive ARB e RQ, la distribuzione firmata, la registrazione e l'ammissione R4. Zero avvii PixInsight e zero chiusure scientifiche.
