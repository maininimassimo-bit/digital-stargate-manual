# BKL-046 | P90 del fondo ZTF rispetto alle differenze non corrette

Per Orione e Cigno sono stati ricostruiti i campioni e riprodotti esattamente i P90 dei modelli già pubblicati. Per M20 sono state verificate le matrici archiviate. Per ciascun campo il confronto usa sei coppie di visite e quattro settori esclusi a turno.

| Campo | Celle comuni | Confronti migliorati, regressione congiunta OLS vs differenze non corrette | Rapporto mediano P90 OLS / non corretto | Confronti migliorati, OLS congiunta vs piani separati |
| --- | ---: | ---: | ---: | ---: |
| Orione | 1.185 | 24/24 | 0,00190 | 10/24 |
| Cigno | 593 | 24/24 | 0,00445 | 12/24 |
| M20 | 154 | 24/24 | 0,00616 | 15/24 |

Anche i piani separati e tutti i bracci Huber esaminati riducono il P90 in 24/24 confronti rispetto alla differenza non corretta, nei rispettivi campi. Sul Cigno rimane valido il precedente rifiuto di Huber rispetto a OLS per il criterio del 10%. Le riduzioni rispetto al fondo non corretto includono la sottrazione dell'offset delle visite. Questo confronto non quantifica il vantaggio incrementale del termine spaziale rispetto a un modello con sola costante. Il rendiconto conserva separatamente i criteri delle iniezioni sintetiche. Restano aperti i test con flusso reale, il fondo assoluto, il guadagno strumentale e la prova nativa.

Per riprodurre, impostare OPENBLAS_NUM_THREADS=1 ed eseguire misura.py con Python -I -S -B passando la radice della custodia H, le directory Filamenti-Campo-Indipendente, Orione-Trasferimento-Differenziale, Cigno-Trasferimento-Differenziale, M20-Modello-Differenziale, M20-Modello-Robusto, il runtime scientifico NumPy/Astropy e un percorso JSON assente. I file FITS e i sorgenti sono verificati per SHA-256. [Metadati ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html)
