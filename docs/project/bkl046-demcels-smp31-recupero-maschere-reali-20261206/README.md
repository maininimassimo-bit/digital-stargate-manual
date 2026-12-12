# BKL-046 — recupero del flusso SMP31 con maschere reali

Sono state proiettate sulle sei pose brevi le maschere DQ di saturazione e bleeding delle otto pose da 800 s. Per ogni posa breve si è usata come modello ciascuna delle altre cinque pose brevi, riproiettata con la WCS. Il flusso di verifica è quello della posa breve prima di applicare la maschera. Le 240 combinazioni condividono pose e maschere, quindi non sono 240 osservazioni indipendenti. [Maschere reali](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/c680b8a411a245ed4d9d9d14ea5a22c7a615bd0e) · [Riferimento fotometrico delle pose brevi](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/3e22d925ae5448703a49e9543634b54bfea369f9)

| Apertura | Errore assoluto mediano, soli pixel visibili | Errore mediano, ampiezza adattata nelle ali | Errore mediano, scala fissata dalle stelle | Casi entro ±5% con scala stellare |
|---|---:|---:|---:|---:|
| 1,5″ | 98,05% | 65,52% | 8,14% | 61/240 |
| 2,5″ | 88,33% | 53,33% | 5,94% | 106/240 |
| 3,5″ | 85,22% | 52,10% | 5,72% | 110/240 |

A 2,5″ la maschera copre dal 30,92% al 45,70% dell'area e sottrae una frazione maggiore del flusso, concentrato verso il centro. Con la scala stellare fissata, l'errore firmato va da −16,09% a +16,22%. Le pose brevi di riferimento conservano differenze di PSF. Il test misura la possibilità di ricostruire il flusso nascosto nelle pose brevi, senza osservare il flusso originario dei pixel saturi nelle lunghe. Il recupero generalizzabile e la qualifica del mosaico rimangono aperti.

I dati sono su H:. Il rapporto è stato replicato byte per byte con SHA-256 3095bb7d076d78d01091605451b75113a9b4597a394112fd685df191c6ac2d07. La sintesi ha SHA-256 75eaacdf772b217e392e865345be6d296d5d66966d7ade18342c7f6ae41546f4.
