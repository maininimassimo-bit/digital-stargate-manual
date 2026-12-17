# BKL-046 · Integrazione Moffat sull'intero campo v585

La verifica ricalcola tutte le celle di 25 × 25 pixel per le 36 geometrie storiche v584. Ogni pixel è integrato sia sulla sua area con Gauss–Legendre tensoriale, sia lungo il bordo dopo aver trasformato il profilo ellittico in coordinate radiali. Il secondo calcolo usa il teorema di Green. Il bordo dell'intero campo è integrato separatamente per il controllo della somma. Il protocollo fissa gli ordini 64 e 128 e le tolleranze originali di 10⁻⁶ elettroni per pixel e 10⁻⁵ elettroni per campo.

Tutti i 22.500 pixel e le 36 somme rispettano le tolleranze. Lo scarto massimo fra le due quadrature a ordine 128 è 1,11 × 10⁻¹⁰ elettroni per pixel. Lo scarto massimo fra la somma dei pixel e l'integrale del bordo dell'intero campo è 1,40 × 10⁻¹⁰ elettroni. Restano nel rapporto gli otto fallimenti storici del controllo distinto Simpson 256–512. Due esecuzioni hanno prodotto lo stesso rapporto.

L'accordo tra le due formulazioni copre tutte le celle del dominio sintetico fissato. Restano da verificare un limite rigoroso dell'errore assoluto, la risposta di un sensore reale e il percorso PixInsight nativo. Il dossier è conservato su H: fisico e il verificatore accetta il dossier v584 e il runtime NumPy come input espliciti.
