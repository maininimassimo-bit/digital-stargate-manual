# BKL-046 · Ali della PSF su quadranti stellari riservati in M20

Il confronto usa un kernel gaussiano e quattro miscele a due gaussiane con la stessa varianza teorica prima del troncamento. Le componenti di ciascuna miscela sono larghe 0,65 o 0,80 volte e 1,4 o 1,8 volte il kernel di base. La discretizzazione integra 5×5 sottocampioni sul reticolo ZTF. La correzione mediana dei centri e la varianza comune sono stimate sugli altri tre quadranti. La selezione del modello minimizza, nelle stelle di quei quadranti, la media degli errori assoluti nella frazione di flusso a 2″ e 3″.

Il kernel singolo è selezionato in tutti i 16 confronti. Sul supporto appaiato di 74–76 stelle per visita, la visita 20180708267083 mantiene un errore mediano di 5,31 punti percentuali a 3″. La miscela fissa migliore a quel raggio scende a 4,77 punti, ma a 2″ sale da 4,44 a 8,12 punti. Nessuna delle miscele provate risolve entrambi i residui in quella visita.

La conclusione vale per la griglia, il criterio di selezione e le stelle misurate. Rimangono da verificare altre famiglie di PSF e la risposta al segnale diffuso. PSF_PIXEL e FILTER_COLOR restano aperti.

Riproduzione su DSG-Shared con `misura.py O:\ O:\BKL046-ZTF-M20-PS1-PSF-Ali-Riservate-20261207 <riscontro-nuovo.json>`. I due avvii hanno prodotto lo stesso SHA-256 16223bd52bd69a2e8103c41cbb89df673530fe63c414045dbb0f56fc14f2f29b. Nessuna prova PixInsight.