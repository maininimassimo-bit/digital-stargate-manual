# Digital StarGate · File di conoscenza v5

L'indice collega nove riscontri e conserva il riferimento alla versione precedente. I byte archiviati sono stati confrontati con quelli del commit di pubblicazione e della revisione fissata della PR #659. Le evidenze BKL-046 sono su H e quelle F06 su K. La ricostruzione storica v1.146 rimane separata da questo aggiornamento. [Indice](conoscenza.json)

## BKL-046 · CFA, dither e Drizzle

Su N11B, il confronto in aperture angolari fisse mantiene gli stessi pixel e lo stesso fondo prima e dopo Drizzle. Le mappe PAM ufficiali cambiano lo scarto al massimo di 0,041 punti percentuali. Il controllo geometrico del Jacobiano su un campo indipendente, 47 Tuc, copre 2.304 posizioni e misura differenze tra −0,082% e +0,049%. L'analisi di covarianza su N11B assume errori gaussiani diagonali sul rivelatore e conserva la dipendenza fra i due ratei ricavati dagli stessi pixel. Gli intervalli condizionati per configurazione escludono zero in 138 righe su 152, che riusano le stesse otto esposizioni.

Il confronto appaiato fra griglie da 0,05″ e 0,025″ per pixel è stato ricalcolato dagli stessi riscontri N11B e Orione. Per Orione l'unità è la sorgente mediata sulle due esposizioni della coppia. Per N11B è la singola esposizione della stessa sorgente. A 0,10″ con pixfrac 1, entrambe le fasi riducono lo scarto assoluto in tutte le unità ammesse. A 0,25″ con pixfrac 0,7 e fase zero, il reticolo più fine migliora 15 sorgenti su 17 nella coppia breve di Orione e una su cinque nella lunga. N11B migliora in una esposizione su otto. I risultati provengono da due repliche dello stesso calcolo. [Confronto appaiato](confronto-scale.json)

I casi discriminanti per una prova nativa a scala confrontabile sono pixfrac 1 con raggio 0,10″ e pixfrac 0,7 con raggio 0,25″. Servono ancora la misura separata del termine di registrazione, la covarianza del rilevatore su campi indipendenti e il confronto con PixInsight build 1719 su ingressi, copertura e griglia equivalenti. Lo stato dei due assi coinvolti resta aperto.

## BKL-046 · F656N e MARS

Il censimento F656N e il confronto ripetuto a NGC 6440 delimitano il campione esterno. Le 66 coppie delle 12 pose complete di NGC 6440 arrivano a un massimo di 16 candidati puliti prima dei tagli, sotto il minimo di 20 per gruppo. Le verifiche di geometria e supporto orientano la ricerca di un'altra coorte per il controllo fotometrico indipendente.

La rilettura sotto blocco su DSG-Shared conferma la prenotazione MARS v12 trattenuta e le impronte già fissate dei record. La ricevuta di rilascio è assente. Il processo PixInsight originale è ancora presente e il servizio emittente risulta fermo al rilevamento. Restano necessari i mandati di recupero, la riconciliazione verificata e l'ammissione R4 per la prova successiva.

## BKL-051 · API-probe R4 F06

Due repliche dei 19 casi verificano l'ingresso attestato del trust, inclusi i rifiuti per chiavi duplicate o scambiate, ruolo difforme, soggetto errato e scadenza. Su due trust di laboratorio, con la stessa directory e lo stesso ledger, il ricongelamento cambia il soggetto verificato da Node e Python. Preflight operativo e ammissione attendono il trust autentico, il ricongelamento, ARB e RQ sul soggetto definitivo, il grant Owner e il supervisore qualificato.

## Criteri e consegna

Restano aperte sette famiglie, 25 assi scientifici e 19 criteri finali. La consegna storica registra 675 originali verificati su GitHub e 33 preservati nello ZIP su H. Restano da verificare la consegna autorizzata dei residui e la ricostruzione completa dalla destinazione.
