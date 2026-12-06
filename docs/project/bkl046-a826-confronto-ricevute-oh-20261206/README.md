# BKL-046 · Riscontro della finestra OH con la posa MUSE integrale

Il riscontro collega l'archivio della posa, il confronto integrale, il pacchetto della finestra e la ricevuta di esecuzione. Rilegge le impronte del cubo integrale, della tabella ridotta originale, del cubo della finestra e del log. Verifica gli ingressi della finestra con il ricevitore fissato e chiede al comparatore di confrontare DATA, STAT, supporto e DQ sui cinque piani interni. I centri e gli indici dei piani devono corrispondere a quelli congelati nel pacchetto.

```bash
python3 -I -S -B confronta.py "$runtime" "$verificatore" "$comparatore" \
    "$archivio" "$pacchetto" "$esecuzione" "$confronto_integrale" "$nuovo_report" \
    --execution-sha256 "$sha_esecuzione" --package-sha256 "$sha_pacchetto" \
    --archive-sha256 "$sha_archivio" --stage "$stage"
```

Il campo `status` vale `EXACT_FIVE_CHANNELS` quando DATA, STAT e supporto coincidono e DQ è uguale se presente. `PAIRED_OUTPUTS_DIFFER` conserva le differenze misurate. Un errore di provenienza, formato o geometria interrompe la prova prima di scrivere il report. L'uguaglianza su cinque piani riguarda il singolo confronto e lascia aperta la validazione scientifica complessiva.

Due esecuzioni del collaudo con FITS sintetici hanno prodotto lo stesso report. I sette riscontri includono alterazioni della catena di impronte, del log, della tabella originale e del FITS della finestra. Con impronte aggiornate, una modifica solo in DQ o solo in DATA è rilevata dal confronto scientifico. La prova reale richiede entrambe le uscite della stessa posa.
