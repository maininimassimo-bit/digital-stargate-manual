# Riproduzione numerica delle mappe PixInsight BLU06

Il verificatore legge i cinque XISF UInt16 originali con impronte fissate e le due mappe Float64 native dell'archivio della prova. Le mappe di lavoro e le copie trattenute coincidono anche come file XISF. Il riferimento indipendente usa somme e somme dei quadrati intere, con normalizzazione ADU/65535 e varianza campionaria n−1. Confronta 5.944.320 valori per mappa.

Il massimo scarto assoluto dal riferimento arrotondato è 1,11 × 10⁻¹⁶ per la media e 2,47 × 10⁻¹⁸ per la varianza. Applicando lo stesso aggiornamento sequenziale di Welford osservato nel produttore archiviato, la conversione iniziale tramite moltiplicazione per il reciproco Float64 di 65535 riproduce esattamente tutti gli 11.888.640 valori. La divisione Float64 diretta lascia 2.115 differenze nella media e 10.059 nella varianza. La differenza identifica il percorso numerico compatibile con i prodotti osservati; non documenta l'implementazione interna di PixInsight.

Il riscontro riproduce i valori dei pixel su DSG-Shared senza avviare PixInsight. Non ricostruisce i metadati dei file, il percorso operativo completo o la varianza fisica del sensore. Due esecuzioni hanno prodotto lo stesso JSON. Eseguire verifica.py passando la radice BKL051 e un nuovo percorso di rapporto, con NumPy disponibile.
