# BKL-046 · Sostituzione del flat nelle due triplette UVIS1 di iaau61

Ho verificato dai FITS che i due dither usano lo stesso P-flat in ciascuna banda, con DFLTFILE e LFLTFILE indicati come N/A. Applico il rapporto fra il flat effettivamente usato e il predecessore CRDS già verificato nel precedente studio. Conservo i centri, le aperture, le maschere e la PAM e ricalcolo la mediana del fondo dopo la sostituzione. I sei riferimenti sono verificati per SHA-256. Nessun pixel delle regioni fotometriche usate presenta flag nei due flat. [Selezione dei riferimenti CRDS](../bkl046-wfc3-grw70-historical-flat-replacement-v1/README.md) · [Protocollo](protocollo.json)

Lo scarto F438W−F814W passa da 20,5116 a 20,5103 mmag. Il cambio di flat altera lo scarto di al massimo 0,0014 mmag fra i tre colori. Il rapporto verifica il contributo di questa specifica sostituzione. L’errore assoluto della calibrazione e le altre componenti del rivelatore restano da quantificare. Il risultato riguarda una sola visita e FILTER_COLOR/2 resta aperto. [Riscontro](riscontro.json)

Ho riprodotto il rapporto dalle copie su H del censimento, dei sei flat originali e di questo incremento. L’archivio conserva gli script, il protocollo, la ricevuta dei riferimenti e il rapporto.

