# BKL-051 F06 · Registro del monitor di illuminazione

Il controllo usa DATE-OBS ed EXPTIME dagli stessi header XISF verificati dall'ingresso CAL-SERIES-04. Collega ogni flat agli intervalli del monitor, verifica il digest del registro della sessione e respinge intervalli sovrapposti, assenti o troppo lunghi. Calcola la media del segnale ponderando ciascun intervallo per la porzione che ricade nell'esposizione. Confronta la variazione fra intervalli, fra pose della stessa coppia e fra tutte le pose della sessione con i limiti forniti dal piano.

Il modello assume che la media registrata per un intervallo rappresenti anche le sue porzioni. Variazioni sotto la cadenza del monitor e l'incertezza sulla sincronizzazione degli orologi richiedono evidenza strumentale nella qualifica. Le impronte di taratura del monitor e di sincronizzazione sono confrontate con quelle dichiarate nel piano. La provenienza di queste attestazioni va verificata prima dell'uso operativo.

Il banco numerico rifiuta nove casi controllati. L'adattatore ha verificato 24 header XISF sintetici e le finestre dei 12 flat, distribuiti fra due sessioni. Ha respinto il registro mancante, l'header alterato e lo scambio dei due registri tra sessioni. Le due repliche dell'integrazione hanno prodotto lo SHA-256 C56FEB6B817AFC6586802A8BD2C8B3512F1137FEE858CAEEFCE1D85A16F3FD1F. Il test di integrazione richiama il lettore e la fixture originali, fissati per hash, sul K fisico.

I limiti numerici di collaudo sono parametri della fixture. Restano da qualificare il monitor reale, i limiti, la sincronizzazione e le acquisizioni originali della 695A-M. Il controllo è candidato per il fascicolo scientifico e non costituisce ammissione R4.
