# BKL-046 · ZTF M20, propagazione del rumore di conteggio

Il modello applica ai pixel di ogni esposizione una varianza indipendente pari al segnale non negativo diviso per il guadagno del FITS. Propaga la varianza attraverso i pesi effettivi della convoluzione mascherata e del contrasto a scacchiera, tenendo conto dei pixel riusati e sottraendo la varianza della media campionaria. L'osservatore ricostruisce anche i valori di contrasto effettivi con gli stessi pesi. Il rapporto precedente viene riprodotto byte per byte. [Protocollo](protocollo.json) · [Misura precedente](../bkl046-ztf-m20-noise-after-local-psf-20261208/README.md)

Contrasto fra scale, mediana sulle coppie ammissibili. Il residuo è calcolato prima per ogni coppia, poi aggregato.

| Massa valida | Gruppo | Coppie | Osservato (DN²) | Modello (DN²) | Residuo (DN²) | Residui positivi |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 90% | Luna alta | 17 | +2,59 | +3,18 | +0,61 | 13 |
| 90% | Controlli | 6 | −0,73 | −0,63 | −0,003 | 3 |
| 95% | Luna alta | 13 | +4,20 | +3,69 | +0,55 | 9 |
| 95% | Controlli | 4 | −0,88 | −0,65 | −0,17 | 1 |

Aggiungendo una varianza indipendente ipotetica di 4 DN² per pixel, alla soglia del 95% il residuo mediano diventa +0,52 DN² per le coppie lunari e −0,15 DN² per i controlli. Questa sensibilità non rappresenta una misura del rumore di lettura. Il calcolo assume indipendenza a monte e usa il segnale osservato come approssimazione della media. Restano aperti la covarianza strumentale precedente al filtro, il contributo della struttura diffusa e l'attribuzione causale. [Riscontro](riscontro.json)

La replica e la verifica della ricostruzione dei pesi producono lo stesso JSON. Per riprodurre, passare al generatore questa directory, gli ingressi del piano completo, l'archivio estratto dei modelli locali, la directory del codice di convoluzione centrale, quella del codice di convoluzione locale, quella del protocollo gaussiano, quella della misura di rumore nativo, il campionatore locale 2019, la directory del rapporto precedente e un nuovo percorso di uscita. Nessuna prova nativa o chiusura scientifica.