# BKL-046 — Calibrazione differenziale ZTF su sei notti della Trifida

Sono stati riprodotti i risultati delle due coppie originarie e verificati i coefficienti delle due pose aggiuntive. Quattordici sorgenti hanno un colore Gaia–PS1 valido. Una partizione conserva sei stelle comuni con colore in tutte le coppie. L'altra resta sotto il minimo. Due esecuzioni danno un riscontro identico. [Piano congelato](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/3989476e1f92a25f12b2cbcbb373205281f6cbce)

| Coppia | Delta P90 a 3 px con colore | Delta P90 a 7 px con colore |
| --- | ---: | ---: |
| 9 maggio–6 giugno | −0,04738 mag | +0,00366 mag |
| 21 giugno–14 luglio | −0,06214 mag | +0,00346 mag |
| 10 maggio–7 giugno | −0,04522 mag | +0,00041 mag |

I delta sono calcolati come filtro empirico meno immagine senza convoluzione, sulle stesse sei stelle. A 3 pixel il segno è favorevole al filtro in tutte le coppie anche con il solo zero point. A 7 pixel il termine colore inverte il segno nella seconda coppia. Questo risultato riguarda la metrica differenziale con calibrazione FITS. Nello stesso campione, la scala di flusso ricavata dalle stelle di addestramento dà segni misti. Il confronto non determina accuratezza fotometrica assoluta, generalizzazione ad altri campi o prestazioni native. PixInsight è rimasto chiuso.