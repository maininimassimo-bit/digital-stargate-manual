# BKL-046 — Estensione del controllo R4 ai record originali v419

Il carico candidato ora fissa la prenotazione trattenuta, l'identità della directory, le impronte di active.json, acquisizione e originale e l'assenza del rilascio. I tre file sono letti con confronto d'identità tra percorso e handle. Le letture sono ripetute attorno ai controlli dei diritti effettivi. Il carico richiede il medesimo riscontro anche dopo il figlio DPAPI.

La matrice precedente di 46 aperture si estende a 60 con sette diritti per ognuno dei due record originali. Comprende scrittura dati e append, attributi, eliminazione, modifica DACL e modifica proprietario. Le aperture richiedono diritti su file esistenti, chiudendo subito gli handle e senza usare i diritti eventualmente ottenuti. Il programma richiede codice 5 per ogni voce e controlla le etichette della matrice.

Sul registro canonico sono state verificate le tre impronte e l'assenza del rilascio. La matrice con tutti i diritti negati è simulata. I casi negativi verificano un append consentito per l'acquisizione, WRITE_DAC consentito sull'originale, una matrice con il conteggio giusto e chiavi errate, un originale alterato, un record mancante e la comparsa di una ricevuta di rilascio dopo la prima lettura. Su NTFS, l'append consentito al token ordinario sul file di prova è stato rilevato e respinto. Nessun record canonico modificato.

La nuova policy V2 del carico richiede i pin aggiuntivi. Il riscontro completa il collaudo offline del rilievo ARB sugli originali. La prova dei diritti con il token SCM vero e gli altri rilievi della revisione restano aperti. Repliche identiche. Nessuna ammissione o esecuzione PixInsight.
