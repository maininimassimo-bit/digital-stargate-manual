# BKL-046 — Guadagno effettivo da coppie ZTF quasi coincidenti

Per CCD08 Q1, la ricerca pubblica di grezzi tra JD 2458290 e 2458292 ha restituito 1.149 pose scientifiche e nessun flat grezzo. Il protocollo usa quindi tre coppie di pose scientifiche in r da 30 s, selezionate sui soli metadati in ciascuna delle notti dell’8, 9 e 31 luglio 2018. Le sei pose sono distinte da quelle usate come casi principali nei precedenti confronti. In ciascuna coppia intercorrono 39–79 secondi. Il massimo disallineamento ai punti WCS controllati è 0,219 pixel.

Le misure usano coppie di pixel adiacenti disgiunte nella differenza temporale, supporto DQ=0 in entrambe le immagini e variazione di livello per cella inferiore o uguale al 3%. La varianza della differenza fra due pixel adiacenti si divide per due per stimare la varianza temporale per pixel. Si sottrae la componente stimata con la stessa operazione sull’overscan e il contributo approssimato della quantizzazione. Il rapporto fra somma dei livelli e varianza attribuita al segnale fornisce il guadagno effettivo. Si riportano sia il MAD in equivalenti gaussiani sia una varianza con code limitate a cinque MAD normalizzate.

| Notte UTC | Celle per direzione | Guadagno effettivo mediano tra direzioni e stimatori, e⁻/DN |
| --- | ---: | ---: |
| 8 luglio | 121 | 5,74–5,90 |
| 9 luglio | 115 | 5,74–5,88 |
| 31 luglio | 121 | 5,84–5,95 |

Gli intervalli confrontano due direzioni e due stimatori, non sono intervalli di confidenza. Il valore nominale registrato è 6,20 e⁻/DN. Se l’intervallo complessivo 5,74–5,95 fosse applicabile a entrambe le pose del precedente confronto CCD08 fra 22 giugno e 9 luglio, il rapporto con il modello Poisson scenderebbe da circa 1,13 a circa **1,05–1,09**. È una sensibilità a un guadagno comune ipotetico. Il campione non determina il guadagno della posa del 22 giugno e non dimostra l’origine del residuo. Restano possibili struttura del cielo, disallineamento subpixel, instabilità dell’illuminazione e componenti di rumore non rappresentate dall’overscan. Una calibrazione del detector richiede una sequenza di livelli controllati con flat e bias grezzi.

Due esecuzioni hanno prodotto byte identici per il rapporto. I 12 FITS sono su H:, legati nel manifest. Il pacchetto H:/K: contiene anche le risposte CSV originali della ricerca dei flat e dell’inventario grezzo. Nessuna esecuzione PixInsight o chiusura scientifica.

- [IRSA — Metadati ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html)
- [EMVA 1288 Linear — metodo delle immagini appaiate e curva photon transfer](https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf#page=10)
- [Confronto CCD08 con DQ=0](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/58169fa1d7073bf6241944679967c66aa32a06b9/docs/project/bkl046-ztf-raw-noise-joint-dq-sky-20261207)
