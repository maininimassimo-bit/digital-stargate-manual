# BKL-046 — dimensionamento della griglia MUSE A826

Il log storico registra 319 × 309 × 3801 voxel per la prima posa e 318 × 309 × 3801 per le altre tre. Il sorgente MUSE 2.8.7 costruisce tre matrici di cubo da quattro byte per voxel e una mappa densa di indici CPL. La tabella di pixel rimane disponibile durante queste allocazioni.

Se il nuovo ricampionamento raggiunge le geometrie storiche con tutte le righe già conteggiate a monte, la somma esplicita di tabella, cubo e mappa densa è 14,28–14,30 GiB con indici da quattro byte oppure 15,67–15,69 GiB con indici da otto byte. Queste cifre omettono le liste per celle con più pixel, gli eventuali indici di selezione, i costi della libreria e quelli del guest. La documentazione CPL corrente descrive cpl_size come long long. Il rapporto mostra entrambi i casi senza attribuire una larghezza verificata al binario in esecuzione. [Tipi CPL ESO](https://www.eso.org/sci/software/cpl/reference/group__cpl__type.html)

Il rapporto dimensiona le allocazioni esplicite sotto ipotesi dichiarate. Le dimensioni effettive, il picco di memoria residente, il tempo rimanente e il costo dello swap richiedono i contatori e il log del nuovo run. Il replay del calcolo coincide byte per byte con SHA-256 31fd7bd969b5c601a8c25029dc446c79bcb3b317e0284ff01b814771c0e77b91. La posa in corso viene osservata dall'esterno senza aprirne i dischi di lavoro.
