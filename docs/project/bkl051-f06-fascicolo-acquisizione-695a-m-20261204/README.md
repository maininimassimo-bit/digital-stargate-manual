# BKL-051 F06 · Fascicolo di acquisizione della 695A-M

Il fascicolo materializza il disegno esistente in 40 blocchi, 20 per sessione e sei pose per blocco. La sequenza confronta attese brevi e lunghe con durata invariata o cambiata, più i controlli appaiati di riconnessione. Il generatore confronta l'ordine con il validatore F06 già collaudato. Le due generazioni hanno restituito file identici. Le durate, le bande di pausa, le tolleranze e le soglie fisiche restano da misurare e fissare sullo strumento. I modelli JSON incompleti non superano il controllo di ingresso.

## Primo fotogramma

- Attestare modello 695A-M, seriale fisico e versione del driver. Usare gain 15, offset 132, binning 1×1 e setpoint −10 °C.
- Completare il piano con D1, D2 e le bande temporali verificate. Conservare il log originale per ciascuna sessione, inclusi ID di connessione, eventi di connessione e disponibilità del driver, inizio e fine delle esposizioni in tempo monotono, riferimento UTC e attestazione dell'allineamento degli orologi.
- Conservare la posa precedente e le cinque successive per ogni blocco, in XISF originale. I nomi nel CSV sono identificativi proposti. Un eventuale nome diverso va associato al suo slot nel registro di acquisizione, preservando il file originale. I registri associano SHA‑256 integrale e dell'header ai fotogrammi.

## Trasferimento fotonico

- Fissare filtro e configurazione invariati, scegliere i livelli verificabili sulla camera e conservare coppie distinte di flat e dark a pari durata nelle due sessioni disgiunte. Registrare gli abbinamenti fra le coppie e fra le singole esposizioni.
- Conservare il registro originale del monitor e le attestazioni della sua calibrazione e dell'allineamento temporale. Per ciascun intervallo servono i limiti di illuminazione e la copertura di tutta la posa, compreso il margine di sincronizzazione.
- Applicare i verificatori fissati nel riscontro prima dell'analisi dei pixel. Il fascicolo prepara l'acquisizione. Revisioni operative, autorizzazioni e ammissione R4 restano i passaggi previsti per la prova PixInsight.

Il censimento locale di DSG-Shared non ha rilevato una camera o un monitor compatibili tra i dispositivi PnP presenti. La verifica riguarda i dispositivi locali identificabili. Per acquisire occorre rendere disponibili la 695A-M e il monitor al sistema di acquisizione e verificare che entrambi producano i registri richiesti.

[Sequenza delle 240 pose](sequenza-240-pose.csv) · [Piano primo fotogramma](piano-primo-fotogramma-da-completare.json) · [Piano trasferimento fotonico](piano-trasferimento-fotonico-da-completare.json) · [Riscontro e impronte](riscontro-pacchetto.json)