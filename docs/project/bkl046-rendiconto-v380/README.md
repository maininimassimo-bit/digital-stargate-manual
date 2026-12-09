# BKL-046 | Rendiconto v380

Il rendiconto integra cinque prove pubblicate dopo v379. Verifica 20 file da GitHub e i due documenti del rendiconto precedente contro le corrispondenti copie su H: e K:. Le repliche di conoscenza e rendiconto restituiscono gli stessi byte.

| Controllo | Esito e dominio |
| --- | --- |
| NGC288, sorgenti iniettate su immagini già ricomposte | Al contrasto massimo provato, il controllo recupera 2, 4, 4 e 8 sorgenti su 320 presso la transizione per somma diretta, Gaia, raccordo sulle ali e riferimento breve. All'esterno i conteggi sono 304, 304, 304 e 308 su 312. |
| NGC288, iniezione prima del raccordo con maschera fissa | 302 posizioni di transizione hanno oltre l'1% di sovrapposizione con la maschera. Ai diversi disallineamenti provati Gaia recupera da 6 a 14 sorgenti su 320 al contrasto massimo della prova. |
| 30 Doradus, banda laterale MUSE | Il contrasto Hα resta positivo in tutte le misure. La diversa finestra blu sposta il contrasto di al massimo lo 0,417%. |
| 30 Doradus, nuclei compatti | Quindici apparizioni nelle aperture analizzate. Nessuna supera la stessa selezione in tutte le immagini di emissione. |
| 30 Doradus, sottrazione del continuo DeMCELS | L'allargamento del profilo sintetico in r inverte il contrasto in otto combinazioni che condividono la posizione con copertura parziale. |

Le prove usano supporti e posizioni ripetuti. Rimangono da verificare la risposta reale dei rivelatori, la PSF comune, l'incertezza su dati indipendenti e il comportamento nativo. I cinque pacchetti non chiudono assi scientifici. Restano aperti 25 assi in sette famiglie e 19 criteri finali dell'Owner. Il file di conoscenza è incrementale e la consegna GitHub completa resta aperta.

Il pacchetto contiene le fonti congelate delle prove. Eseguire `python -I -S -B consolida.py CARTELLA_PACCHETTO NUOVO_OUTPUT` per ricostruire i documenti.