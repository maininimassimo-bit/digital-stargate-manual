# BKL-046 | Trasferimento dello zero dipendente dalla PSF a Orione

Il banco riproduce esattamente il rapporto nominale delle quattro visite. Le stesse 79 stelle sono misurabili con tutte le larghezze. Per ciascuna visita e partizione spaziale si stima lo zero nominale verso PS1 sulle sole stelle di calibrazione. Sulle stesse stelle si misura la correzione differenziale dovuta alla larghezza. Si verifica poi sulle stelle dell'altra metà, alternando le due metà in ascensione retta e in declinazione.

| Fattore | Scarto verso PS1 con zero comune | Scarto verso PS1 con zero differenziale | Scarto tra visite dopo calibrazione |
| --- | ---: | ---: | ---: |
| 0,90 | 0,08715 mag | 0,03385 mag | 0,04480 mag |
| 1,00 | 0,03147 mag | 0,03147 mag | 0,04144 mag |
| 1,10 | 0,16308 mag | 0,03041 mag | 0,04067 mag |

I valori sono mediane dei rispettivi scarti assoluti mediani nei 16 confronti con il catalogo o negli otto confronti fra visite. La ricalibrazione riduce lo scarto PS1 in tutti i 16 confronti per ciascuna larghezza variata. La correzione va da −0,0897 a −0,0797 mag per 0,90 e da +0,1589 a +0,1704 mag per 1,10. Dopo calibrazione, 1,10 migliora lo scarto rispetto alla larghezza nominale in 14/16 valutazioni PS1 e in 7/8 fra visite. Le partizioni riusano molte stelle e non sono osservazioni statisticamente indipendenti. Il campo è indipendente da M20, ma il risultato riguarda stelle isolate. Restano aperti il trasferimento alle coppie affollate su un campo indipendente, il flusso assoluto e il confronto nativo.

Per riprodurre, impostare OPENBLAS_NUM_THREADS=1 ed eseguire misura.py con Python -I -S -B passando Orion-Poisson-GLS/fonti, Orion-PSF-Stelle-Reali, M20-Coppie-PS1-Donatori-Zero-Differenziale e un percorso JSON assente. [Cataloghi Pan-STARRS](https://catalogs.mast.stsci.edu/docs/panstarrs.html)
