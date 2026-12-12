# BKL-046 | Aggiornamento del file di conoscenza

Questa versione consolida la matrice precedente e il riscontro del fondo diffuso e della consegna storica. Aggiunge le prove J-PLUS, il controllo LAMOST e la propagazione della covarianza Gaia XP agli assi FILTER_COLOR/1, FILTER_COLOR/3 e FILTER_COLOR/4. Dieci fonti sono state rilette dai commit immutabili su GitHub e confrontate byte per byte tramite SHA-256 con le copie su H:.

Per la coppia 418/612, il confronto nominale favorisce il mantenimento dei flussi firmati. I due intervalli formali al 95% includono il valore J-PLUS e nessuno dei nove incroci LAMOST supera i criteri sul colore blu. La regola operativa per questo caso è conservare i campioni originali, registrare l’eventuale variante di azzeramento e mantenere la coppia fuori dagli standard assoluti. Rimangono da qualificare un riferimento indipendente e il confronto con SPCC in una prova ammessa da R4.

Il file conserva **4.920 requisiti**, **sette famiglie**, **25 assi aperti** e **19 criteri finali da soddisfare**, con **zero chiusure scientifiche**. La rilettura storica documenta **674 originali su 708** disponibili e verificati su GitHub. I 34 residui restano nell’archivio fisico verificato. Questa versione è un aggiornamento intermedio della bozza di consegna.

Per rigenerare il file usare `riconcilia.ps1 -top <radice-archivio-BKL046>` con PowerShell 7 e GitHub CLI. Lo script verifica le fonti archiviate contro il commit fissato e conserva la matrice e i criteri ereditati integralmente.
