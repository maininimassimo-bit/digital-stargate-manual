# R4 · Riconoscimento di una pubblicazione interrotta

Il catalogo usa le impronte della baseline e le ricevute ARB/RQ comuni per stabilire l’ordine dei 23 passaggi. I file nuovi precedono le sostituzioni. `RegistryIdentity` precede `CURRENT.json`, che viene pubblicato per ultimo. Il catalogo confronta i byte osservati con la sequenza, controlla l’identità e la protezione del lock e rifiuta una prenotazione attiva. Le decisioni di ripresa e riapertura richiedono l’autorità prevista.

In replica NTFS, con firme effimere e un file separato che rappresenta il valore di registro, la prova ha riletto tutti gli stati parziali e quello completo. Ha respinto un RQ mancante, un file con un’impronta estranea, un file pubblicato fuori sequenza, un lock senza protezione, un’identità di lock diversa e una prenotazione attiva. Il verificatore comune ha riconosciuto i 17 membri al termine.

Il banco riproduce le interruzioni tra aggiornamenti completati e la loro rilettura. La tenuta a interruzioni di alimentazione e la scrittura effettiva di HKLM non fanno parte di questa prova. Il catalogo non modifica la configurazione canonica e non apre il gate.
