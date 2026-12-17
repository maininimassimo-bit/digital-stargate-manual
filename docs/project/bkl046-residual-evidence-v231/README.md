# BKL-046 · IC 1805 · trasferimento delle varianze di fondo tra CCD

Ho stimato le due varianze marginali e la correlazione senza usare le misure del riquadro da prevedere. Nella stessa notte, ogni gruppo di verifica esclude dall'addestramento i riquadri che condividono il CCD della posa di riferimento o quello della posa appaiata, ciascuno nel proprio ruolo. La prova tra notti usa soltanto l'altra coppia di pose. I due modelli hanno le stesse varianze marginali stimate. Uno aggiunge o sottrae il termine di covarianza previsto.

| Epoca | Apertura | Differenza | Somma |
| --- | --- | --- | --- |
| 2003 | 3×3 | 17,8% → 10,1% | 16,4% → 22,9% |
| 2003 | 7×7 | 35,9% → 16,6% | 37,4% → 54,2% |
| 2013 | 3×3 | 24,1% → 9,8% | 28,3% → 37,3% |
| 2013 | 7×7 | 58,5% → 14,7% | 52,4% → 56,7% |

La tabella riporta l'errore relativo assoluto mediano nella stessa notte, dal modello a covarianza nulla al modello con covarianza stimata. Per le aperture 3×3 e 7×7 la correzione aiuta la differenza e peggiora la somma in entrambe le epoche. La mediana con uguale peso per gruppo CCD conferma la direzione per le differenze. Nel 2003 entrano 26 riquadri su 30. I quattro esclusi hanno soltanto sei riquadri di addestramento. Nel 2013 entrano tutti i 218.

Applicando il modello con covarianza tra le due notti, l'errore mediano delle differenze 3×3 e 7×7 è circa 74–75% sul 2003 e 292–297% sul 2013. Queste prove riusano le pose e le maschere già analizzate. Misurano il trasferimento delle stime sui residui illuminati di IC 1805. Non permettono di attribuire la differenza tra notti a una singola causa. L'incertezza nel dominio fisico e la prova del ricampionamento nativo restano aperte.
