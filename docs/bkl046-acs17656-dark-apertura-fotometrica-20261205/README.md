# BKL-046 · Riscontro dei dark nell'apertura ACS di NGC 104

La replica da 150 s jfdp02vdq ha 303 pixel comuni su 317 con la maschera originale. La rimozione in memoria del solo bit 4096 lascia 303 pixel. La rimozione del bit 8192 ne ammette 6 in più e porta il supporto sopra la soglia del 97%. Rimuovendo entrambi i bit, i pixel ammessi in più sono 13. Nessuno dei 13 porta il bit 16 in alcuno dei due dark disgiunti. Imporre anche l'assenza del bit 16 lascia quindi immutati supporto e flussi in entrambe le prove. Nella posa primaria jfdp02vfq il supporto rimane 316/317 con tutte le maschere.

Con la rimozione del solo 8192, lo scarto della posa replica rispetto alle due brevi è +2,80% e +3,64%. Con la rimozione di entrambi i bit è +3,21% e +4,05%. Il confronto riguarda l'apertura congelata e la ricorrenza del bit 16 nei dark. L'assenza di quel bit da sola non risolve l'origine dei flag né dimostra l'affidabilità fotometrica dei pixel aggiunti. Il risultato è controfattuale e non autorizza la modifica di una maschera operativa.

Due repliche coincidono byte per byte. Il verificatore riceve, nell'ordine, le directory NumPy/Astropy e SciPy, la directory dei FITS e delle PAM, il dossier di sensibilità, il rapporto NGC 288 per zona, la directory dei dark e un nuovo output. [Confronto per tutta l'area del rivelatore](../bkl046-acs17656-dark-disgiunti-20261205/README.md)
