# BKL-046 — Traccia MAST di DrizzlePac per NGC288

Analisi dei trailer originali MAST per j9l9ab010 e j9l9ad010 e delle esposizioni brevi j9l9abyoq e j9l9ada9q. I quattro log in testo e i quattro trailer FITS hanno lunghezza coerente con il catalogo MAST. Il verificatore confronta le evidenze estratte dalle due rappresentazioni.

In ogni associazione i trailer riportano dieci chiamate AstroDrizzle 3.11.0 successive a CALACS. Sei abilitano Driz_CR. Le due finali, una FLT e una FLC, registrano resetbits=4096, crbit=4096, inmemory=False e driz_cr_corr=False. Entrambi i chip della posa breve corrispondente entrano in Final Drizzle.

Il sorgente DrizzlePac 3.11.0 distingue i due passaggi. Driz_CR produce la maschera. Il passaggio finale invoca updateInputDQArray, che applica il bit ai pixel mascherati nel DQ del FITS di ingresso. L'opzione driz_cr_corr riguarda il prodotto corretto separato. Il manuale STScI documenta il significato del bit 4096.

I trailer individuano la fase che può scrivere il bit sui prodotti in esame. La corrispondenza pixel per pixel richiede le maschere storiche oppure una riproduzione che recuperi gli stessi pixel. La ricalibrazione CALACS isolata verifica il DQ prima di DrizzlePac. La fotometria delle pose brevi rimane da qualificare.

- [STScI — flag DQ ACS](https://hst-docs.stsci.edu/acsdhb/chapter-3-acs-calibration-pipeline/3-4-calacs-processing-steps)
- [DrizzlePac 3.11.0 — costruzione maschera](https://github.com/spacetelescope/drizzlepac/blob/8431c6b858b06e2fd1261f88d61869aee44ffbed/drizzlepac/drizCR.py#L374)
- [DrizzlePac 3.11.0 — scrittura nel FITS di ingresso](https://github.com/spacetelescope/drizzlepac/blob/8431c6b858b06e2fd1261f88d61869aee44ffbed/drizzlepac/adrizzle.py#L741)
