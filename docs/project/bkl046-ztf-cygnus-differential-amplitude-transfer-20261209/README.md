# BKL-046 | Trasferimento differenziale a ZTF CCD02 Q4 nel Cigno

Sono state verificate tutte le otto immagini e maschere archiviate per le quattro visite in banda r del campo 768. Il rivelatore CCD02 Q4 è distinto dal CCD08 Q1 di Orione e M20. Il motore pubblicato di Orione è riutilizzato per proiezione WCS, selezione di celle, iniezioni e fit. Sono eleggibili 593 celle, con 134, 159, 142 e 158 per settore e con 36 e 41 celle nelle due aperture.

| Modello | Massimo aumento P90 vs minimi quadrati | Minimo trattenuto a 1 DN | 2 DN | 4 DN | 8 DN |
| --- | ---: | ---: | ---: | ---: | ---: |
| Minimi quadrati | riferimento | 93,58% | 93,57% | 93,58% | 93,61% |
| Huber 1× | 12,06% | 93,15% | 94,46% | 96,26% | 97,65% |
| Huber 0,75× | 15,17% | 93,29% | 94,60% | 96,31% | 97,69% |

Tutti i modelli mantengono almeno il 90% nella visita originale e trasferiscono meno del 5% alle altre in tutte le iniezioni. I due modelli Huber superano il tetto del 10% di peggioramento del P90 e non superano il criterio congiunto. Il termine di confronto per il P90 sono i minimi quadrati, il cui esito positivo riguarda quindi le soglie di conservazione e trasferimento. La misura del P90 rispetto al fondo non corretto e i test su sorgenti reali restano da verificare. Il controllo conserva anche il segnale comune alle quattro visite. Il risultato riguarda i profili sintetici provati. Nessuna prova nativa o chiusura scientifica.

Per riprodurre, impostare OPENBLAS_NUM_THREADS=1 ed eseguire misura.py con Python -I -S -B passando BKL046-ZTF-Filamenti-Campo-Indipendente-20261207, BKL046-ZTF-Fondo-Residui-Orione-Trasferimento-Differenziale-20261209, BKL046-ZTF-Fondo-Residui-M20-Modello-Robusto-20261209, il runtime scientifico NumPy/Astropy e un percorso JSON assente. I dati di acquisizione, i FITS e i sorgenti sono verificati per SHA-256. [Metadati ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html)
