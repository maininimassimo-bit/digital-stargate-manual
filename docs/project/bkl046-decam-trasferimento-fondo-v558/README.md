# DECam S12 — trasferimento del rumore del fondo alle sorgenti

BKL-046, asse NOISE_FLUX/1. Sulle sei pose in banda r si misurano aperture di controllo su una griglia fissa a passo 64 pixel. Si usano gli stessi raggi 8 e 12 e lo stesso anello 18–24 delle sorgenti v556. Le aperture richiedono DQ 0, peso finito positivo e un segnale nel nucleo compatibile con il fondo secondo la soglia del protocollo. Le strisce pari di ciascuna visita stimano il fattore di correzione. Le strisce dispari quantificano la stabilità del fattore nel fondo, separatamente dalla prova sulle sorgenti.

Le sei pose forniscono 620–743 aperture di controllo per partizione. Nelle strisce pari, la dispersione del fondo è 1,356–1,718 volte il sigma diagonale a raggio 8 e 1,488–1,933 a raggio 12. Il rapporto tra strisce dispari e pari resta entro ±10% in 10/12 verifiche.

Le 256 sorgenti di verifica e la dispersione di riferimento di v556 sono state riprodotte integralmente. La tabella riporta la dispersione robusta della differenza di flusso normalizzata fra le due pose.

| Programma | Raggio | Pesi ufficiali | Intera varianza riscalata | Solo eccesso stimato del fondo |
| --- | ---: | ---: | ---: | ---: |
| 2020B-0253 | 8 | 1,684 | 1,068 | 1,208 |
| 2020B-0253 | 12 | 1,334 | 0,790 | 0,920 |
| 2021A-0244 | 8 | 1,264 | 0,888 | 0,959 |
| 2021A-0244 | 12 | 1,401 | 0,897 | 0,953 |
| 2021A-0923 | 8 | 1,023 | 0,623 | 0,730 |
| 2021A-0923 | 12 | 1,143 | 0,631 | 0,675 |

La soglia ±10% è soddisfatta in 1/6 confronti con i pesi ufficiali, 1/6 riscalando l’intera varianza e 3/6 aggiungendo soltanto l’eccesso stimato del fondo. La stima del fondo usa la mediana della varianza per pixel nell’anello e il termine della media del fondo, con un limite pari alla varianza totale ufficiale. È un’approssimazione locale valida per il confronto dei modelli, senza una misura indipendente della componente fotonica della sorgente. Nessuna delle due correzioni supera tutti i confronti.

Due esecuzioni hanno prodotto lo stesso JSON. SHA-256 di `riscontro.json` `f15bc23d658401bd9123d37b29cbe4d279efcebac6fd82a5a9a4b52ee0f18a71`.
