# BKL-046 · Preflight del launcher Variable15

Il preflight verifica il descrittore di deployment, le firme distinte ARB e RQ, il legame della RQ con la ricevuta ARB e il perimetro di host, sessione e runtime. La prenotazione R4 deve essere pronta per la stessa operazione. I record attivo e acquisito devono coincidere e restare stabili tra le due letture. Il digest della prenotazione include l’identità della richiesta, il soggetto, il manifest candidato e il binding dei percorsi.

La verifica prima dell’avvio rilegge l’eseguibile PixInsight, i tre file generati e il trust del supervisore. Un ticket o un percorso di claim già presente ferma l’ingresso. Il preflight restituisce gli argomenti verificati. L’integrazione con la custodia che avvia il processo e mantiene viva la prenotazione resta da qualificare.

Il collaudo su DSG-Shared ha letto il binario installato, usato il renderer esatto e verificato quindici rifiuti. Ha usato firme effimere e un custode simulato. Il pacchetto non attesta revisioni di produzione, ammissione R4 o esecuzione PJSR. Per riprodurre, usare collauda.cjs con il renderer e i moduli esatti del suo soggetto, una copia locale dei tre moduli preflight e una directory di lavoro nuova. [Renderer Variable15](../variable15-renderer-20261203/README.md)
