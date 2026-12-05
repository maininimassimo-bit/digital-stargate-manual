# BKL-046 MARS · Copie FITS codificate prima di SPFC

Le copie di Orion e M20 sono su H:, accanto al riscontro e al generatore. La codifica float32 usa 131.072 DN per unità e −1.024 DN a zero sul supporto valido. Ogni pixel con DQ diverso da zero ha la sentinella positiva zero. Tutti i pixel di ciascuna immagine sono stati riletti e confrontati bit per bit con l'encoding atteso. Gli originali sono stati aperti in sola lettura e vincolati per SHA-256.

Ogni copia contiene 9.461.760 pixel. L'errore massimo della conversione inversa è 0,0000611 DN in Orion e 0,0001221 DN in M20. I campioni WCS coincidono sui 1.089 punti verificati per campo. Le carte scientifiche sono state confrontate integralmente al netto delle carte strutturali FITS riscritte dal writer e delle carte di codifica. Le copie hanno CHECKSUM e DATASUM validi. Una seconda scrittura riproduce gli stessi byte. Il verificatore rifiuta l'alterazione di un valore valido o della sentinella di un pixel escluso.

Questi prodotti sono ingressi candidati prima di SPFC. L'orientamento PJSR, i campioni riletti dal processo e la pubblicazione sotto custodia R4 restano da qualificare. I FITS completi sono conservati su H:. GitHub contiene le impronte e il generatore. Nessun avvio PixInsight o richiesta di ammissione.
