# Controllo indipendente STScI a 40 e 400 secondi

Usare la coppia FLC GO14949 indicata da STScI, con F606W e la stessa estensione SCI 1. Verificare durate, guadagni, chip e intestazioni. Usare le tre posizioni in coordinate di rivelatore pubblicate nel notebook. Registrare la separazione predetta dai WCS tra le due esposizioni e mantenere il disallineamento come limite del confronto su coordinate comuni.

Su ciascuna regione usare un ritaglio da 200×200 pixel, un'apertura circolare di raggio dieci pixel e una dilatazione verticale di due pixel della componente satura centrale. Misurare separatamente DQ esattamente 256 e DQ che include 256. Riportare anche il conteggio con la sola apertura circolare, il numero di pixel e l'eventuale bordo raggiunto dalla componente.

Applicare la PAM d'archivio usata nello studio e la mediana dopo taglio iterativo a tre sigma del ritaglio. Usare la stessa maschera in coordinate di rivelatore per la coppia, come nell'esempio, e riportare la sensibilità a tale scelta con i WCS. Il controllo è numerico e separato dal caso GO9433, che usa pose, calibrazioni e regime di flusso differenti.
