# BKL-046 | Copertura appaiata con covarianza apertura–fondo

Il calcolo rilegge i protocolli originali 0292 e 0299 e i rapporti 0293 e 0300 dall’archivio fisico. Ricostruisce le decisioni di copertura su tutti i 3.072 gruppi già esistenti, con otto immagini sintetiche per gruppo. Le due stime sono confrontate sugli stessi gruppi. Le campagne di sviluppo e verifica usano semi distinti e restano separate. Le probabilità del test appaiato e gli intervalli del bootstrap a 20.000 estrazioni sono riportati per regime, senza correzione per confronti multipli.

| Regime di verifica | Intervallo con covarianza, gruppi coperti | Intervallo senza covarianza, gruppi coperti | Osservazione |
| --- | ---: | ---: | --- |
| Fondo piatto, rumore comune più bianco, flusso vero | 246/256 | 256/256 | Omettere la covarianza moltiplica per 5,01 la semiampiezza mediana |
| Gradiente con anello asimmetrico, valore atteso dell’operatore | 241/256 | 247/256 | L’operatore ha un bias di +48,4 elettroni rispetto al flusso vero |
| Gradiente con anello asimmetrico, flusso vero | 107/256 | 114/256 | La copertura del flusso vero rimane bassa |
| Anello contaminato, valore atteso dell’operatore | 239/256 | 245/256 | L’operatore ha un bias di −53,9 elettroni rispetto al flusso vero |
| Anello contaminato, flusso vero | 51/256 | 42/256 | La direzione del confronto cambia con il valore di riferimento |

Nel regime con rumore comune, anche lo sviluppo mostra il medesimo effetto, con semiampiezza mediana moltiplicata per 4,88 e conteggi 245/256 e 256/256. L’apparente incremento di copertura senza covarianza va quindi letto insieme alla larghezza. Nei due regimi con bias, la buona copertura del valore atteso dell’operatore coesiste con la scarsa copertura del flusso vero. La regola per NOISE_FLUX è verificare insieme copertura, larghezza e bias, con un riferimento esplicito, prima di promuovere uno stimatore.

La rilettura riguarda fondi medi con geometria fissata e gruppi sintetici già archiviati. Restano aperti il comportamento con geometrie e selezioni adattive, la ripetibilità osservativa e il confronto con un esito nativo ammesso. Zero nuove immagini, zero avvii di PixInsight e zero chiusure scientifiche.

Per replicare, passare a `verifica.py` la cartella dell’archivio dei 33 originali e il runtime NumPy. Le due coppie di rapporti storici sono vincolate ai protocolli dalle impronte originali.
