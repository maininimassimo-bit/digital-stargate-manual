# SMP31, controllo del recupero su una posa da 590,7106 s

La posa c4d_190108_080340, EXPNUM 809856, è separata dai sei riferimenti da 30 s. Tutti i 558 pixel entro 3,5 arcsec hanno DQ zero. Il test applica otto maschere proiettate di saturazione e bleeding da esposizioni da 800 s. Compara il flusso ricostruito con quello effettivamente misurato prima di applicare le maschere. I modelli sono fissati usando solo le stelle. La procedura è ripetuta a risoluzione nativa e dopo aver portato riferimento e controllo a una PSF comune di 1,693 arcsec, prima di applicare le maschere.

| Raggio 2,5 arcsec | Solo flusso visibile, bias mediano | Scala stellare 2,5 arcsec, bias mediano | Entro ±5% | Scala 3,5 arcsec con traslazione, bias mediano | Entro ±5% |
| --- | ---: | ---: | ---: | ---: | ---: |
| Risoluzione nativa | −84,36% | +6,52% | 9/48 | +10,25% | 0/48 |
| PSF comune | −80,30% | +4,91% | 27/48 | +8,90% | 0/48 |

Con PSF comune e sola scala a 2,5 arcsec, gli scarti vanno da +3,80% a +7,62%. La correzione di scala e traslazione, che migliorava il bias nelle ali osservate delle pose da 800 s, aumenta qui la sovrastima del flusso ricostruito. Le 48 combinazioni riusano la stessa osservazione della stessa nebulosa. DQ zero consente il confronto con i pixel misurati. La linearità assoluta resta da verificare. In questa estensione InstCal il picco misurato è 39832,32 e il valore SATURATE riportato è 10427,17, senza una conversione verificata fra le due quantità. La prova non recupera il flusso dei nuclei realmente saturi da 800 s e non chiude un criterio scientifico.
