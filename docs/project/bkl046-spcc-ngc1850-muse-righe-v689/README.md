# BKL-046 · NGC 1850 · contributi delle regioni di riga v689

Si ripetono le estrazioni v687–v688 per il bersaglio Gaia DR3 4661271076597871488 e i cinque controlli nelle tre visite MUSE. Tutte le integrazioni a spettro intero coincidono con le misure pubblicate entro 1e-12 relativo. Si sostituiscono quindi i campioni nelle regioni di Hα e [S II] con un continuo locale lineare stimato sulle bande laterali. Si usano due ampiezze per ogni regione. I valori sono in Å in aria. Le finestre sono compatibili con le posizioni attese nell'ammasso e la finestra larga intorno a Hα può includere [N II]. La sostituzione è un test di sensibilità a regioni di lunghezza d'onda, senza identificazione delle singole righe. [Velocità sistemica misurata per NGC 1850](https://doi.org/10.1051/0004-6361/202142928)

| Finestra | Stretta | Larga | Bande laterali per il continuo |
| --- | ---: | ---: | --- |
| Hα e dintorni | 6562–6575 | 6548–6593 | 6526–6545 e 6596–6615 |
| [S II] e dintorni | 6719–6742 | 6714–6748 | 6689–6710 e 6752–6773 |

Per distinguere esattamente i tre contributi si lavora sul logaritmo e si sottrae la media dei logaritmi dei cinque controlli, equivalente alla normalizzazione moltiplicativa con media geometrica. Il passaggio dalla mediana v688 a questa media è esplicito. La variazione logaritmica differenziale totale è la somma del termine con le due finestre sostituite, del contributo della finestra F673N e del contributo della finestra F656N con segno opposto. In tabella ciascun termine è riportato come fattore meno uno. I valori percentuali dei singoli termini si compongono in modo moltiplicativo.

| Visita rispetto al 2021-02-06 | F673N/F656N totale | Con finestre sostituite | Contributo Hα e dintorni | Contributo [S II] e dintorni |
| --- | ---: | ---: | ---: | ---: |
| 2019-01-14 | −11,51% … −6,81% | −11,40% … −5,92% | −1,65% … −0,30% | −0,06% … +0,21% |
| 2020-11-21 | −10,61% … −2,75% | −10,12% … −2,74% | −0,97% … +0,47% | −0,20% … +0,04% |

Gli intervalli coprono cinque modelli e due ampiezze delle finestre. Lo scarto è presente dopo la sostituzione in tutte le configurazioni e le due regioni testate ne spiegano solo una parte. Continuo, ali delle righe oltre le finestre, contaminazione e residui strumentali possono ancora contribuire. Nessuna chiusura scientifica BKL-046.

## Riproduzione

Passare a separa-righe.py la radice dell'archivio BKL-046 e il percorso dei pacchetti Python NumPy, Astropy e SciPy. Lo script verifica le impronte delle evidenze e dei FITS su H:, ricalcola le integrazioni e controlla additività e coerenza con le misure precedenti. Due esecuzioni hanno prodotto JSON identici.
