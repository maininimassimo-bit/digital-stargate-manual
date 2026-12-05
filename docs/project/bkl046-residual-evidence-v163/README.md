# BKL-046 · Effetti sui selettori che condividono campioni Float32

Il riesame ha riletto e verificato tramite SHA-256 117 piani d'integrazione nativi e 12 piani sorgente originali. Su 61 dei 64 casi storici, i campioni delle 353 coppie ammissibili di Primary2048 intersecano 1.602 confronti stimati. Il riferimento razionale, la compensazione, il valore nativo e lo stato di soglia sono stati ricalcolati dai valori memorizzati. I 407 testimoni bersaglio coincidono esattamente con le registrazioni storiche.

Sono state enumerate 783 assegnazioni locali al budget minimo per coppia, con esponente osservato e al massimo 1 ULP per campione su 350 coppie e 2 ULP sulle altre tre. Ognuna delle 353 regioni ha almeno un'assegnazione che soddisfa il 5% per tutti i suoi testimoni bersaglio e conserva le soglie assolute e relative già rispettate. La prima assegnazione nell'ordinamento deterministico ha conservato tutti i 1.195 confronti già entro il 5% che condividevano i campioni. Il modello mantiene fissi i riferimenti, il supporto e i campioni fuori dal perimetro.

I 580 fallimenti nativi restano osservazioni storiche. I 173 testimoni impossibili entro gli esponenti osservati motivano una prova nativa separata su precisione e rappresentazione. La realizzabilità delle assegnazioni in PixInsight e la validazione scientifica rimangono aperte. Il calcolo si applica al solo banco storico esaminato e usa il limite del 5% e quello assoluto di 10⁻⁶ senza modificarli.

Nessuna nuova prova PixInsight, nessuna ammissione e nessuna chiusura scientifica.
