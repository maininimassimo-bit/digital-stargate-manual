# DECam S12 — Controllo della scala fotometrica fuori blocco

Ripetere v462 con gli stessi FITS, modelli di correzione, abbinamenti e soglie di luminosità. Dividere le sorgenti in blocchi da 512 righe. Per ogni blocco stimare le scale relative di trasparenza usando soltanto le sorgenti negli altri blocchi. Applicare quelle scale alle sorgenti del blocco escluso per tutti i modelli, senza rifare la selezione delle sorgenti. Richiedere almeno 12 sorgenti per stimare ciascuna scala e almeno 12 per valutare ogni gruppo di luminosità.

Riportare il P95 della dispersione relativa e il suo cambiamento rispetto a v462 per campione completo e nelle due classi fissate a 10.000 ADU. Riportare l'effetto del flat rispetto all'overscan e quello dell'aggiunta della mappa di zero sullo stesso flat. Se il segno cambia, rendicontarlo senza cambiare selezione o soglie. Il controllo misura la sensibilità al riuso delle sorgenti per stimare la trasparenza su queste due notti.
