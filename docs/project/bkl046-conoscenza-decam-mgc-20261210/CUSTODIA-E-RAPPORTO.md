# BKL‑046 · Custodia e rapporto MGC su DSG‑Shared

Aggiornamento del 10 dicembre 2026 per il confronto DECam r di Orione con MARS e MGC. Riguarda l’integrazione in replica dell’asse sui filamenti analitici e sulle componenti diffuse a basso contrasto. Il rendiconto della milestone riporta 4.920 requisiti, 25 assi aperti, sette famiglie aperte e zero chiusure scientifiche. [Contesto scientifico](README.md)

| Controllo | Evidenza verificata | SHA‑256 del riscontro |
|---|---|---|
| Finestra e processo originale | Un testimone Qt è stato chiuso normalmente. La conferma ha associato l’ora di uscita ottenuta dallo stesso handle Windows all’identità del processo, alla richiesta e alla prenotazione simulata. | `767562d0ed4f117926cb78702a103d9e4fef05b9da37f0f0eea12ce73c4b01db` |
| Custodia NTFS e conferma | Un processo indipendente ha tentato di scrivere ricevuta, impostazioni e verbale. La scrittura è stata respinta prima e dopo l’uscita del testimone e durante la verifica. Una firma alterata e un orario di uscita diverso sono stati respinti. Gli handle sono stati rilasciati dopo la conferma verificata. | `a0966ca9c4ae8c3ce7688e7b894080ffb973fd541417e89a1bf0aa6494406f8e` |
| Rapporto MGC firmato | Il runtime Python isolato ha misurato 8.376.324 pixel, tutti entro la tolleranza. Il sigillo collega il rapporto alla conferma terminale e al manifest del runtime. Le due firme sono state verificate rileggendo entrambe le copie archiviate. | `a0966ca9c4ae8c3ce7688e7b894080ffb973fd541417e89a1bf0aa6494406f8e` |
| Autorità di firma candidata | Il verificatore ha respinto l’attestazione della precedente operazione differenziale, un launcher alterato, revisioni mancanti o scambiate, autorizzazioni scadute e chiavi riusate fra ruoli. | `bb7e35a9db959ae916728a951a9c590398f99ca34a2f3376262cf7a94adb43be` |

La replica usa i FITS di Orione, prodotti XISF sintetici, una prenotazione simulata e chiavi effimere. La prova nativa richiede la qualifica del launcher operativo, le attestazioni e revisioni che coprono la correzione MGC e l’ammissione R4. Dovrà verificare la provenienza delle due immagini dalla stessa invocazione PixInsight e il significato fisico della scala numerica. [Coordinamento e attestazioni](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/659)
