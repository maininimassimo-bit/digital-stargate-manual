# BKL-046 · Continuo SHASSA su due finestre nel campo ZTF etichettato M20

Il campo 153 offre misure del continuo in due finestre centrate a circa 6440 e 6770 Å. Il controllo riusa il supporto comune ZTF, PS1 r, PS1 i e SHASSA Hα. Il continuo viene riproiettato separatamente tramite il suo WCS. Per ciascun pixel Hα si prende la mediana dei campioni validi su una griglia 5×5, con almeno 20 campioni finiti. Tutti i 371 pixel Hα di partenza sono utilizzabili. Vengono confrontate anche le mappe Hα sottratta non smussata e in banda precedente alla sottrazione.

Su supporto identico, la regressione su un piano affine usa tre quadranti e predice il quarto. Si aggiunge il continuo SHASSA, PS1 i, oppure entrambi come covariate. Con il solo continuo SHASSA la correlazione di rango ZTF r–Hα smussata varia da circa 0,48 a 0,46 nell'apertura centrale larga e da 0,62 a 0,42 in quella periferica larga. Includendo entrambi i proxy i valori sono circa 0,46 e 0,48. Con Hα non smussata, nel modello con entrambi, sono 0,39 e 0,42. La mappa del continuo vicino a Hα incide soprattutto nella parte periferica di questo campo.

Le mappe SHASSA del continuo e della riga condividono la riduzione e non costituiscono verifiche statisticamente indipendenti. La griglia 5×5 approssima la scala della mappa smussata e non impone una risposta angolare identica. I risultati restano misure di associazione e non danno una calibrazione assoluta. Il criterio scientifico resta aperto.

L'archivio H/K conserva i tre FITS originali con impronte nel codice. Per ripetere collocare i FITS accanto a confronta.py ed eseguire `python -I -S -B confronta.py <radice-fonti-BKL046> <scratch> <report-nuovo.json>`. I due replay hanno dato byte identici.

- [SHASSA, prodotti del campo 153](https://amundsen.swarthmore.edu/ImagePages/153.html)
- [Gaustad et al., Southern H-Alpha Sky Survey Atlas](https://doi.org/10.1086/323969)
- [Controllo PS1 i sul medesimo campo](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/d5b0ff95a71c4400acbb058120cfea5a4c59e7fa)
