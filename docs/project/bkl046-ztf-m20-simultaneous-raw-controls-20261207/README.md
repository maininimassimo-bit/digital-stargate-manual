# BKL-046 — Controlli grezzi contemporanei a M20

Sono confrontati i quadranti Q1 dei CCD 08, 12, 14 e 15 nella stessa esposizione del 22 giugno 2018 e in tre esposizioni di controllo del 19 giugno, 8 luglio e 9 luglio. I riscontri FITS legano i quattro CCD allo stesso istante e associano la stessa identità dell’amplificatore al quadrante e alla sua striscia di overscan. Gli URL e gli SHA-256 dei 16 FITS sono registrati in `inputs.json`.

Per ogni quadrante si calcola la mediana in 121 celle interne da 256 × 256 pixel. Si confrontano le coordinate di rivelatore nei quattro giorni. Il procedimento non usa riproiezione celeste né maschere DQ. La correzione sottrae la mediana dei 30 pixel di overscan riga per riga. I valori calibrati provengono dai log dell’intero quadrante e impiegano uno stimatore diverso. Il confronto non assegna una causa fisica al rialzo.

Eseguire `misura.py riscontro.json` con Astropy 7.2.0 e NumPy 2.3.5. Il rapporto contiene P10, P50 e P90 delle differenze fra celle corrispondenti e le mediane di overscan per posa. È un riscontro offline per DIFFUSE_BACKGROUND. Nessun avvio di PixInsight o chiusura scientifica.

- [IRSA — Metadati ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html)
- [Misura precedente sulle stesse celle di cielo nel CCD08](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/4764905d12ad31adb053a0af53a0bd304cff40f5/docs/project/bkl046-ztf-m20-raw-calibration-20261207)
- [Confronti calibrati ricavati dai log](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/477a975ca6f65d7c565b4213391b8e01eb25fbc5/docs/project/bkl046-ztf-m20-pipeline-logs-20261207)

## Risultato

Il 22 giugno il livello grezzo è più alto in tutti e tre i CCD di controllo. Rispetto alle due notti di luglio, le mediane grezze delle differenze vanno da 96 a 172 DN. Dopo sottrazione dell’overscan vanno da 196 a 237 DN. Rispetto al 19 giugno, l’overscan cambia i contrasti dei controlli di meno di 1 DN. Il CCD15 ha la variazione maggiore fra i due stadi nei confronti con luglio, circa 101 DN.

Il rialzo compare su più aree del piano focale già prima della calibrazione. Resta aperta la causa fisica e resta necessaria la validazione nativa prevista per BKL-046. Due esecuzioni del protocollo producono byte identici per il rapporto.
