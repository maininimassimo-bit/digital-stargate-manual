# BKL-051 F06 · Sensibilità alle esclusioni nel disegno a 288 pose

Per ognuna delle due sessioni sono stati verificati i 20 blocchi connessi. Il calcolo mantiene l'ordine fisico e il termine di trascinamento originali. Considera un blocco eseguito con storia temporale disponibile, la cui risposta viene esclusa in seguito. Un blocco saltato o con storia ignota richiede una verifica diversa. I controlli appaiati di riconnessione non entrano in questa analisi.

| Sessione | Termine per il primo blocco | Peggiore amplificazione della varianza con un'esclusione a rango pieno | Coppie che riducono il rango |
| --- | --- | ---: | ---: |
| 1 | Assente | 7,54× | 4/190 |
| 1 | Presente | 20,28× | 24/190 |
| 2 | Assente | 19,58× | 4/190 |
| 2 | Presente | 500,40× | 43/190 |

Nel modello con l'indicatore, togliere il primo blocco rende inestimabile quell'indicatore e lascia stimabili i contrasti elencati. Il fattore 500,40× riguarda invece un'esclusione che lascia il rango pieno. Due esclusioni esauriscono i gradi di libertà residui del modello con indicatore anche quando il rango è preservato.

Le varianze sono relative allo stesso modello completo e assumono errori indipendenti di uguale varianza a livello di blocco. Il calcolo usa frazioni esatte e verifica il caso peggiore con un nuovo adattamento. Le repliche sono identiche. Il roster resta candidato, senza misure della camera e senza ammissione R4.
