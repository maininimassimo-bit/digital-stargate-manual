# BKL-046 · Verifica della geometria degli esporti CFA

Il comparatore verifica struttura FITS, positività dei pesi nei 24 campioni e accordo con una sola delle 32 ipotesi del [controllo asimmetrico](../cfa-geometria-copertura-20261203/). Registra le impronte degli esporti, il residuo dell'ipotesi riconosciuta e quello della seconda più vicina. Una convenzione diversa da quella prevista richiede revisione del piano prima del confronto di copertura. Il verificatore non ruota, riflette o riscrive gli esporti.

Il collaudo ha riconosciuto tutte le 32 ipotesi in FITS simulati. Ha respinto peso nullo, dati senza alcuna corrispondenza e geometria FITS errata. Il comando accetta runtime Astropy/NumPy, ZIP geometrico e percorso nuovo del rapporto. Senza ulteriori argomenti esegue il collaudo. Con --fits riceve i due esporti RGB e pesi. L'autenticazione del processo e delle ricevute resta una verifica separata.
