# DECam S12 — trasferimento della covarianza del fondo ai flussi nativi

BKL-046, asse NOISE_FLUX/1. La prova riproduce le 256 sorgenti di verifica per raggio di v556. Per ciascun programma esclude entrambe le sue pose dalla stima del kernel di covarianza del fondo v563 e dal fattore scalare diretto. Il fattore di scala fotometrica fra le due pose è appreso sulle sole strisce pari di quel programma. Tutti i modelli di varianza usano gli stessi flussi e lo stesso residuo di verifica nelle strisce dispari.

Si confrontano la mappa ufficiale diagonale, il kernel applicato a tutta la varianza, il kernel applicato alla sola componente stimata del fondo e il fattore scalare applicato alla stessa componente. Per i modelli limitati al fondo, la varianza stimata dei pixel nel nucleo è la minore fra la varianza ufficiale e la mediana nell’anello locale. Nell’anello si usa tutta la varianza ufficiale. La parte residua resta diagonale. La componente stimata del fondo rappresenta il 64–87% della varianza totale mediana a seconda del gruppo. La decomposizione è un modello da verificare e non una misura indipendente della statistica fotonica delle sorgenti.

| Programma | Raggio | Pesi ufficiali | Kernel su tutta la varianza | Kernel sul fondo | Fattore scalare sul fondo |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2020B-0253 | 8 | 1,684 | 0,975 | 1,128 | 1,252 |
| 2020B-0253 | 12 | 1,334 | 0,755 | 0,897 | 0,928 |
| 2021A-0244 | 8 | 1,264 | 0,710 | 0,808 | 0,903 |
| 2021A-0244 | 12 | 1,401 | 0,775 | 0,850 | 0,872 |
| 2021A-0923 | 8 | 1,023 | 0,643 | 0,744 | 0,774 |
| 2021A-0923 | 12 | 1,143 | 0,702 | 0,748 | 0,748 |

La dispersione standardizzata rientra nel ±10% dall’unità in 1/6 confronti con i pesi ufficiali, 1/6 con il kernel sulla varianza totale, 0/6 con il kernel sul solo fondo e 2/6 con il fattore scalare sul fondo. Il kernel validato parzialmente sulle aperture di fondo sovrastima l’incertezza in diversi gruppi di sorgenti. Il trasferimento diretto al catalogo resta non qualificato. Il risultato è limitato a S12 in banda r e alle aperture forzate.

Due esecuzioni hanno prodotto lo stesso JSON. SHA-256 di `riscontro.json` `5e137480cb82eab22ab03324c2e5794c8ad8622666c257ed1b301b68b1258831`.
