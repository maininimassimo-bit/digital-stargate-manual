# BKL-046. Scomposizione del contrasto fotometrico v396

La rilettura degli otto header SCI conferma esposizioni di 90 secondi. MAGZERO e MAGZPT differiscono di 2,5 log10 del tempo di posa, con errore massimo di 0,000394 mag. Usare il flusso per secondo con MAGZPT oppure il flusso integrato con MAGZERO riproduce quindi, entro tale precisione, la convenzione di questi header.

Nel contrasto g−r a 12 pixel di v395, la differenza tra i termini di punto zero g−r degli header vale 1,181–1,199 mag. Per semplice scomposizione algebrica rappresenta circa il 90–95% del contrasto osservato. Rimane 0,065–0,134 mag attribuito congiuntamente alla misura strumentale e al riferimento SkyMapper. Questo calcolo non adatta e non convalida i punti zero, e non dimostra l'origine della loro differenza.

La conversione comune ipotetica con i guadagni A/B dichiarati potrebbe variare il contrasto di al massimo 0,104 mag. Il test non applica guadagni al flusso e non presume le unità dei sei frame senza BUNIT. Serve un confronto di calibrazione attraverso prodotti della stessa posa o osservazioni di riferimento adatte. Le due repliche sono identiche. Nessun avvio PixInsight e nessuna chiusura scientifica.