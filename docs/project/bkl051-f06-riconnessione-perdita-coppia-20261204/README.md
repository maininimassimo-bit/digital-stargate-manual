# BKL-051 F06 · Perdita di una coppia di riconnessione

La variante da 336 pose ha sei differenze appaiate per sessione e cinque termini da stimare. La perdita di una coppia lascia al massimo cinque osservazioni. Anche con rango pieno non rimane un grado di libertà residuo. Mantenendo i 16 blocchi connessi e sei pose per blocco, il minimo dimensionale per conservare un grado di libertà dopo la perdita di una coppia è sette coppie per sessione, cioè 360 pose complessive e 24 più della variante di laboratorio precedente.

Il banco cerca due sequenze complementari che stimano gli effetti di riconnessione a D1 e D2, la deriva lineare e quadratica e la differenza di pausa. Simula tempi e pause su profili distinti. L'errore dei timestamp e quello della differenza di pausa sono limitati esplicitamente. Una disuguaglianza sui valori singolari fornisce un margine inferiore per il valore singolare minimo anche dopo ciascuna singola omissione. Non assume che le pause reali rispettino gli stessi limiti.

Su 539 sequenze certificate nei tre profili usati per la scelta, la coppia scelta ha limite superiore sul numero di condizionamento di 8,18 in quei profili. Nei tre profili separati il limite peggiora fino a 46,99 e 35,55 nelle due sessioni. Rimane il rango certificato, ma questi valori mostrano perché il rango da solo non attesta la precisione degli effetti. Con valori sintetici esatti il recupero dei coefficienti dopo ogni singola omissione ha errore assoluto massimo di 1,23 × 10⁻¹⁴. I controlli rifiutano differenze di pausa nulle, differenze di pausa determinate dalla sola durata e incertezza temporale che impedisce di provare l'ordine.

I due rapporti coincidono byte per byte con SHA-256 4ecf217d6e32897ce851b06979ada844d0f92506564480940558c09bf0b5fa8e. Il piano operativo resta quello congelato. La sequenza da 360 pose è un riferimento per una futura revisione dopo aver misurato durate, pause, provenienza e incertezza degli orologi sulla camera. Nessuna acquisizione fisica, prova PixInsight o richiesta R4.

[Variante da 336 pose](../bkl051-f06-riconnessione-ingresso-laboratorio-20261204/README.md)
