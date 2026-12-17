# GO9433 — Ricerca di picchi nella posa breve lungo le scie

Riprodurre dai FITS i quattro componenti v468 e proiettare ciascun pixel della scia nella posa breve sottraendo la traslazione congelata e usando i WCS delle esposizioni. Cercare entro tre pixel dai punti proiettati ogni massimo locale stretto su otto vicini. Richiedere un picco superiore al fondo locale di almeno 35 elettroni e cinque volte l'ERR del pixel. Conservare i picchi con DQ non nullo separatamente e misurare il flusso di ciascun picco secondo l'apertura breve congelata da cinque pixel.

Confrontare ogni posizione con il catalogo appaiato v757 a 1,5 pixel e conservare tutti gli esiti sopra soglia. Confrontare il flusso breve misurato e scalato per la durata con il solo conteggio registrato nel componente lungo. Il controllo cerca candidati nella posa breve, senza attribuire l'origine fisica della scia e senza stabilire il flusso stellare recuperato.
