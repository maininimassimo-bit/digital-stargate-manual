# Trasferimento della correzione di larghezza PSF tra due visite del Cigno

Sono state riprodotte byte per byte le misure precedenti sulle viste del 1 e del 30 luglio 2018. Il confronto usa le stesse 21 coppie e 60 stelle isolate, con quattro divisioni spaziali. Per ogni direzione, lo zero nominale rimane stimato nella visita di destinazione. Si applica alla stessa coppia la sola differenza di zero dovuta alla larghezza PSF, stimata nella visita di origine. La differenza stimata localmente rimane come controllo. I risultati riportano mediane tra le quattro mediane di scarto assoluto, in magnitudini.

| Larghezza | Visita di destinazione | Zero comune | Correzione locale | Correzione trasferita |
| --- | --- | ---: | ---: | ---: |
| 0,90 | 1 luglio | 0,1108 | 0,0367 | 0,0576 |
| 0,90 | 30 luglio | 0,1421 | 0,0852 | 0,0626 |
| 1,00 | 1 luglio | 0,0550 | 0,0550 | 0,0550 |
| 1,00 | 30 luglio | 0,0890 | 0,0890 | 0,0890 |
| 1,10 | 1 luglio | 0,0811 | 0,0744 | 0,0706 |
| 1,10 | 30 luglio | 0,0578 | 0,0932 | 0,0991 |

Per larghezza 0,90, la correzione trasferita riduce lo scarto del totale rispetto allo zero comune in entrambe le direzioni. Per larghezza 1,10, il trasferimento verso il 30 luglio aumenta lo scarto delle coppie, da 0,0578 a 0,0991 mag, anche se riduce quello delle stelle isolate tenute fuori dalla stima da 0,1527 a 0,0467 mag. Il comportamento delle stelle isolate non basta quindi a selezionare la correzione per le coppie.

Le quattro divisioni riusano le stesse coppie e le medesime stelle compaiono nelle due visite. I risultati sono descrittivi e mantengono aperta la verifica congelata a quattro visite. Il confronto trasferisce un termine differenziale, con uno zero nominale locale. [Prodotti ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html) · [Cataloghi Pan-STARRS](https://catalogs.mast.stsci.edu/docs/panstarrs.html)

Per riprodurre, usare `OPENBLAS_NUM_THREADS=1` e Python `-I -S -B` con `misura.py`, passando in ordine le directory Cigno-Coppie-PS1-PSF, Filamenti-Campo-Indipendente, M20-Coppie-PS1-Osservate, Orion-Poisson-GLS/fonti, il runtime scientifico NumPy/Astropy e un nuovo file di uscita.
