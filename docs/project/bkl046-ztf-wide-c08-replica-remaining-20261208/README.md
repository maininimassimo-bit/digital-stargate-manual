# BKL-046 · Sette notti rimanenti del campo CCD 08, quadrante 1

La selezione mantiene la stessa query del primo lotto. Si usa il primo filefracday di ogni notte. Dopo le prime sei, restano sette notti distinte. Nella query ci sono 14 righe perché il 7 luglio ha due acquisizioni. Il secondo lotto non riusa le notti del primo.

Nelle sette notti sono stati recuperati due prodotti su 21. Il FITS scientifico del 12 agosto 2020, 2607×2608 pixel, copre geometricamente 29/29 coppie e 31/31 stelle di riferimento. La maschera verificata è del 12 luglio 2020 e appartiene a un'esposizione diversa. I 45 tentativi senza prodotto del lotto hanno restituito HTTP 503. Il manifest conserva ogni URL e codice.

Sulle 13 notti distinte dei due lotti sono disponibili due immagini scientifiche, una maschera e tre PSF di riferimento. Nessuna notte dispone ancora di immagine, maschera e PSF della stessa esposizione. La geometria dimostra che è possibile coprire il campo delle coppie, mentre la replica fotometrica resta in attesa dei prodotti abbinati. Due esecuzioni del verificatore hanno prodotto byte identici. Le immagini recuperate sono conservate con hash su H: e K:.

Per rigenerare il JSON usare verifica.py con gli stessi argomenti del primo lotto e indicare la directory di questo dossier al posto della directory del primo. Il controllo della maschera verifica i campi CCD_ID, AMP_ID, ORIGNAME e identità dell'esposizione, secondo lo schema effettivo del FITS. [Primo lotto e distinzione dei puntamenti](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/35cc422fdb2c15c9cf25fa1294d6aec2ae7818a1)
