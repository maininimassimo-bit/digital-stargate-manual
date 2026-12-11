# BKL-046 | Recupero alternativo dei FITS NGC 663

L'accesso ai quadranti originali ha restituito due immagini scientifiche intere e una PSF centrale, oltre alla maschera verificata nel primo tentativo. Restano da recuperare otto prodotti su dodici. Le richieste restanti hanno restituito HTTP 503 oppure un errore di connessione. Il catalogo cloud pubblico ZTF offre le tabelle degli oggetti e delle curve di luce. Il confronto richiede i pixel dei quadranti, le maschere e i template PSF delle esposizioni fissate. [Prodotti ZTF nel registro pubblico AWS](https://registry.opendata.aws/ztf/)

Il quadrante scientifico del 1 settembre e la maschera ritagliata coincidono con una traslazione intera di (384, 1067) pixel. La trasformazione è stata verificata sulle posizioni delle 69 coppie, tutte all'interno di entrambe le immagini con il margine del controllo. Il residuo massimo della trasformazione è 4,55×10⁻¹³ pixel. L'allineamento non richiede interpolazione. Per questa visita manca ancora la PSF, quindi nessuna visita è completa.

Due riletture hanno riprodotto il medesimo rapporto. L'archivio include i quattro FITS e i manifest di entrambe le acquisizioni. [Coorte congelata](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/96df8121affe0994e796f4183b865bb3a10e7344)
