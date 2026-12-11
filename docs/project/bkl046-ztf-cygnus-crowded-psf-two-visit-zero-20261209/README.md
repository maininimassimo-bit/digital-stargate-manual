# BKL-046 | Verifica dello zero PSF su due visite del Cigno

Sono state confrontate le visite del 1 e del 30 luglio 2018, con PSF centrali e log verificati. Tutte le 21 coppie congelate hanno fit a due componenti validi per le tre larghezze. Per costruire lo zero si usano 60 stelle isolate disgiunte dai bersagli e comuni alle due visite. Si ripetono quattro partizioni spaziali, con 30 stelle di stima per volta.

| Larghezza | Scarto del totale rispetto a PS1, zero comune | Scarto del totale, zero specifico | Scarto del contrasto |
| --- | ---: | ---: | ---: |
| 0,90 | 0,1370 mag | 0,0690 mag | 0,0740 mag |
| 1,00 | 0,0748 mag | 0,0748 mag | 0,0739 mag |
| 1,10 | 0,0669 mag | 0,0867 mag | 0,0813 mag |

I valori sono mediane sulle quattro partizioni dopo aggregazione per coppia. Sul campione il fattore 0,90 migliora dopo la correzione differenziale; il fattore 1,10 peggiora. Il contrasto resta un confronto distinto e non dipende dallo zero. I risultati riguardano le stesse coppie e due sole visite. Il confronto congelato a quattro visite resta aperto. Anche il servizio alternativo sondato non ha restituito le PSF mancanti. Nessuna prova nativa.

Per riprodurre, usare OPENBLAS_NUM_THREADS=1 e Python -I -S -B passando Cigno-Coppie-PS1-PSF, Filamenti-Campo-Indipendente, M20-Coppie-PS1-Osservate, Orion-Poisson-GLS/fonti, il runtime scientifico NumPy/Astropy e un nuovo output. [Prodotti ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html) · [Cataloghi Pan-STARRS](https://catalogs.mast.stsci.edu/docs/panstarrs.html)
