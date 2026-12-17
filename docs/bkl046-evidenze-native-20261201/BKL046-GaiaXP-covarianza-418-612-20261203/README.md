# BKL-046 | Covarianza Gaia XP per il colore differenziale 418/612

Le due righe continue Gaia DR3 provengono dal file ufficiale ESA 453971–458057. Il file completo (1.070.438.431 byte) è conservato su H. Lo SHA-256 e l’ETag multipart ricostruito sono nel manifest. Per ogni sorgente sono stati verificati identificativo, basi BP/RP, dimensione e definitezza positiva delle matrici di correlazione dei coefficienti.

Con la matrice di campionamento GaiaXPy 2.2.0 e le curve OAJ già fissate, il flusso ricostruito coincide con i campioni pubblicati entro 1,7×10⁻⁶ di errore RMS relativo, con riscala positivo stimato vicino a uno. La stessa verifica per gli errori marginali resta entro 4,5×10⁻⁷. In J0378 e J0395 il contributo RP è zero per entrambe le sorgenti. [Gaia DR3 BP/RP, dati e covarianza](https://doi.org/10.1051/0004-6361/202243680) · [Calibrazione esterna Gaia DR3](https://doi.org/10.1051/0004-6361/202243880)

| Stima di J0378−J0395 (612 meno 418) | Nominale, mag | Mediana Monte Carlo, mag | Intervallo centrale 68%, mag |
| --- | ---: | ---: | --- |
| Campioni firmati | −0,061 | −0,062 | [−0,584, +0,465] |
| Campioni negativi azzerati | −0,592 | −0,463 | [−0,825, −0,103] |
| Spostamento sugli stessi campioni simulati | −0,531 | −0,398 | [−0,722, −0,085] |

La propagazione lineare dà σ = 0,509 mag per la differenza firmata, assumendo indipendenza tra le due sorgenti. Le 20.000 estrazioni riproducibili campionano coefficienti gaussiani con le covarianze pubblicate e usano le stesse estrazioni per entrambi i trattamenti. Cinque estrazioni hanno almeno un integrale non positivo e sono escluse da entrambe le serie. Il risultato esclude sistematiche, covarianza tra sorgenti e incertezza della risposta strumentale. Il valore J-PLUS di +0,010 mag rientra negli intervalli centrali al 95% di entrambi i trattamenti. La preferenza nei valori nominali, da sola, lascia aperta la discriminazione scientifica.

Replay con `propaga.py <directory> <cartella-XP-VizieR> <cartella-curve-JPLUS> <file-modello-GaiaXPy> <runtime-NumPy>`, NumPy 2.3.5 e OPENBLAS_NUM_THREADS=1. Il modello ufficiale GaiaXPy con SHA-256 fissato è conservato su H insieme ai due coefficienti estratti. Credito per i dati alla missione Gaia ESA e al Data Processing and Analysis Consortium.
