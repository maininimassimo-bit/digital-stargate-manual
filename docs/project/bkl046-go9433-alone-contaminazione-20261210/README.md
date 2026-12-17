# BKL-046 — Sorgenti concorrenti lungo gli aloni delle scie

Nella posa A8 il controllo rileva da due a sei massimi per regione fuori dall'intorno della sorgente principale. Proiettare i massimi sulle pose lunghe ed escludere l'intorno da cinque pixel riduce la carica dell'alone trasversale del 4,48% per 1071, dell'1,93% per 284 e dello 0,034% per 1152. Per 1079 i massimi rilevati non intercettano i pixel dell'alone entro cinque pixel. Le due elaborazioni dalle copie H e K coincidono byte per byte.

Questo controllo delimita l'effetto delle sorgenti rilevate sopra la soglia adottata. Rimangono da quantificare le sorgenti più deboli, quelle sovrapposte vicino al picco principale e la calibrazione della risposta tra le esposizioni. Il risultato confluisce nel rendiconto v479 senza chiudere l'asse saturazione e contaminazione.
