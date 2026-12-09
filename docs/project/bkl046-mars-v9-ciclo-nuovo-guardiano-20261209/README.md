# BKL-046 MARS/ZTF, ciclo di prenotazione sul nuovo R4

Due esecuzioni su DSG-Shared hanno usato il guardiano candidato esatto, lo scanner Windows e un registro NTFS isolato su C:. Le identità dei percorsi e del lock sono rilevate da handle reali. Il documento di configurazione proviene dalla replica e viene verificato dagli stessi moduli che controllano il CURRENT e le identità nel guardiano. Non viene letta o installata la policy HKLM di produzione.

Il guardiano ha acquisito la prenotazione di orientamento BKL-046, associato il processo testimone mediante PID e tempo di creazione, osservato l'uscita e prodotto la ricevuta di rilascio. Durante l'acquisizione, i concorrenti con identità di milestone BKL-049 e BKL-051 hanno ricevuto l'errore Windows 32. Tempo di creazione errato, rilascio prematuro e perdita del trasporto hanno lasciato la prenotazione trattenuta senza ricevuta di rilascio. Un CURRENT alterato è stato rifiutato prima di creare active.json.

Il testimone avviato è Python. Nessun launcher scientifico o PixInsight, nessuna ammissione canonica. Il test usa un CURRENT di laboratorio per la custodia fisica e non sostituisce le verifiche di firma e installazione.
