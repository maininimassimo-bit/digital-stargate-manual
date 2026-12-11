# Sorgenti concorrenti lungo l'alone trasversale

Riprodurre dai FITS la regione trasversale a tre pixel v478. Proiettarla sulla posa A8 invertendo WCS e traslazioni qualificate nei confronti precedenti. Cercare sul rettangolo che contiene la proiezione, con un margine di sette pixel, massimi stretti rispetto agli otto vicini. Richiedere eccesso rispetto alla mediana locale 11×11 almeno 35 elettroni e almeno otto volte ERR. Registrare anche i candidati con DQ non nullo.

Su A8 escludere i massimi entro sei pixel dal picco identificato in v472. Riportare gli altri massimi sulla posa lunga, registrando la loro distanza minima dai pixel dell'alone. Ripetere il conteggio dell'alone escludendo i pixel entro tre e cinque pixel dai massimi concorrenti proiettati. Usare gli stessi fianchi di fondo del conteggio intero, senza ricalcolarli in base al ritaglio escluso. Conservare separatamente il risultato pieno e quelli con esclusione.

I risultati verificano la sensibilità a sorgenti concorrenti rilevabili in A8 con queste soglie e non escludono sorgenti più deboli, sovrapposizioni entro il raggio di esclusione della sorgente principale o strutture assenti su A8.
