# R4 · Ripresa per singola fase di pubblicazione

Il candidato avanza di una sola fase alla volta. Usa il catalogo prodotto dal verificatore delle firme ARB e RQ, confronta il prefisso osservato sotto custodia con quello previsto e controlla l'impronta del membro da pubblicare. Crea un file temporaneo univoco nella directory di destinazione, sincronizza i byte e li rilegge. Prima della sostituzione ricontrolla prefisso e autorità. Dopo l'operazione pretende l'avanzamento di una sola fase. Il registro precede `CURRENT.json`.

In replica, il collaudo ha percorso tutte le 23 fasi e ha conservato 22 file di staging residui. Ha respinto un candidato alterato, la revoca dell'autorizzazione e una prenotazione comparsa nel rilevamento immediatamente precedente alla sostituzione. Rieseguire la ripresa al termine non scrive altri dati e non riapre il gate. Il verificatore finale ha accettato tutti i 17 membri del pacchetto.

Per la produzione serve un adattatore che ottenga osservazioni dal vero handle esclusivo, verifichi il mandato e protegga namespace e destinazioni da scritture concorrenti estranee prima delle sostituzioni. Nel test questi controlli sono esercitati tramite una replica e `RegistryIdentity` è rappresentato da un file. Il modulo non contiene un avvio di produzione né una richiesta di ammissione.
