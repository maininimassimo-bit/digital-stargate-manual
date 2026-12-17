# BKL-046 · ZTF M20, sensibilità per annata del residuo di rumore

Si riutilizzano il campione a massa valida 95%, i pesi e le stesse 512 realizzazioni della prova precedente. La nuova diagnostica calcola le mediane per anno, la mediana delle mediane e la ripetizione del confronto togliendo un anno alla volta. Il precedente risultato viene riprodotto byte per byte. [Protocollo](protocollo.json) · [Simulazione precedente](../bkl046-ztf-m20-conditional-noise-envelope-20261208/README.md)

Con uguale peso alle quattro annate lunari, il residuo mediano è **+0,634 DN²**, sopra la fascia condizionata del 95% da **−0,501 a +0,512 DN²**. Escludendo il 2021, il 2023 o il 2025, il residuo rientra nella rispettiva fascia simulata. Resta sopra la fascia escludendo il 2024. Il 2025 contribuisce con sette delle 13 coppie lunari. [Riscontro](riscontro.json)

A questa soglia, il 2024 è l'unico anno rappresentato in entrambi i gruppi, con due coppie lunari e due controlli. La differenza fra le mediane residue è +0,302 DN², entro la fascia simulata da −1,008 a +1,056 DN². La diagnostica evidenzia la copertura temporale limitata. L'origine del residuo resta aperta e la fascia condizionata dipende dalla covarianza e dal rumore assunti a monte.

Due esecuzioni hanno prodotto JSON identici. Per riprodurre, usare gli ingressi della simulazione precedente con la sua directory aggiunta prima del percorso di uscita e un nuovo protocollo di sensibilità per annata. Nessuna prova nativa o chiusura scientifica.