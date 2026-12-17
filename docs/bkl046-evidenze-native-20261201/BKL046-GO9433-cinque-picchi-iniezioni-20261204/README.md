# BKL-046 · Iniezioni empiriche nelle finestre dei cinque picchi GO-9433

Nelle dieci finestre Deep47Tuc si usano le vere primarie e due profili stellari donatori per finestra, esclusi dalla stima della PSF. Si iniettano profili a posizioni ruotate alla separazione del candidato, con due intensità, e si verifica la linearità prima di ricavare il risultato per un terzo livello. Il fit mantiene fissate le posizioni della primaria, del candidato, del punto iniettato e dei vicini. Per ogni combinazione di banda, maschera e modello di fondo si esaminano 50 casi, che riusano cinque primarie, le pose, le posizioni ruotate e i donatori.

La risposta all'incremento è quasi lineare, con recupero mediano fra 96,9% e 99,5%. Il flusso assoluto in presenza dei residui della primaria varia molto di più. Con il nucleo intero e il fondo quadratico, nessuna delle 50 iniezioni per banda rientra tra il 50% e il 150% del flusso atteso ai livelli esaminati. Il P90 dello scarto assoluto a flusso iniettato zero è 11,34% del flusso primario di riferimento in F606W e 9,60% in F814W in questo modello.

| Flusso iniettato rispetto alla primaria | F606W, fondo planare | F606W, fondo quadratico | F814W, fondo planare | F814W, fondo quadratico |
|---:|---:|---:|---:|---:|
| 0,3% | 22/50 | 14/50 | 26/50 | 31/50 |
| 1% | 46/50 | 45/50 | 49/50 | 45/50 |
| 2% | 47/50 | 46/50 | 50/50 | 50/50 |

La tabella esclude i pixel a meno di sei pixel dal centro della primaria e conta gli esiti entro il 50–150% del flusso atteso. In tale configurazione il P90 dello scarto assoluto a flusso iniettato zero è fra 0,35% e 0,52% del flusso primario, secondo banda e fondo. Per 1563 il rapporto secondaria/primaria stimato in F606W era circa 0,27–0,55%, della stessa scala di questi residui.

Il banco misura la risposta ai profili aggiunti in queste immagini, senza introdurre nuovo rumore di conteggio o simulare l'intero rivelatore. La completezza individuale e la classificazione astrofisica dei picchi restano aperte. Le due repliche producono lo SHA-256 9EF0B980E6710D5D4EF814AD70818B94AC646EC9E8991886AB3DC510B6749987. Nessuna prova nativa PixInsight e nessuna chiusura scientifica per questo riscontro.
