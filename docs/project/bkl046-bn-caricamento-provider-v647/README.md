# BKL-046 — Caricamento del provider dopo la verifica delle revisioni

Il launcher legge una sola copia dei file di deployment e verifica le impronte del descrittore e del provider. Controlla l'ancoraggio, il runtime e le firme ARB e RQ prima di caricare il codice del provider. Poi confronta la chiave pubblica dell'operatore con quella del firmatario restituito dal provider, prima di contattare il peer.

Nella replica isolata, il caso integro ha caricato il provider una volta e ha ricevuto una risposta del peer simulato. Cinque configurazioni con file assenti, impronte difformi o firma RQ errata sono state respinte con zero caricamenti. Il caso con firmatario diverso è stato respinto dopo il caricamento e prima di qualsiasi chiamata al peer. Il banco ha usato chiavi effimere.

Su DSG-Shared l'ancoraggio canonico resta assente e la prenotazione MARS resta trattenuta. L'audit si è fermato prima dell'ammissione. Il registro macchina e active.json sono rimasti intatti. PixInsight è rimasto chiuso.

[Riscontro](riscontro.json) · [Caricatore](provider.cjs) · [Launcher](launcher.cjs)
