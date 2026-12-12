# BKL-046 · Identità dei processi della prenotazione MARS trattenuta

Due riletture del registro R4 e dell'inventario CIM su DSG-Shared hanno restituito lo stesso rapporto. Il record attivo coincide con quello acquisito. I PID del custode e del processo padre registrato sono assenti. Il numero di PID del chiamante ora appartiene a un processo creato dopo il padre registrato. È ancora visibile un processo PixInsight della sessione interattiva che riporta il PID del padre registrato e una data di creazione successiva a quella del padre.

Il servizio emittente risulta fermo e il file di rilascio è assente. La discendenza CIM è un riscontro di inventario riferito a questa osservazione. L'uscita del padre e il riuso del numero di PID non attestano l'uscita di PixInsight o la liberazione della prenotazione. Per la riconciliazione serve la procedura autorizzata per questa identità. Il registro è stato letto senza scritture e nessun processo è stato chiuso.

Il verificatore legge quattro classi di evidenza: record attivo, originale e acquisito, presenza del file di rilascio, processi e stato del servizio. Scrive il rapporto in un nuovo file di evidenza. La semplice presenza futura di un file di rilascio richiederebbe una verifica separata del suo contenuto. [Separazione dei mandati R4](../bkl046-evidenze-native-20261201/mars-v12-separazione-mandati-20261205/riscontro.json)
