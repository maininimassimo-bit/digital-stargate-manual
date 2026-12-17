# BKL-051 F06 · Fotometria ottica da originali XISF

Il lettore collega la misura di un impulso al suo fotogramma XISF e al registro del fotodiodo attraverso le impronte dichiarate. Rilegge integralmente il fotogramma a impulsi, due riferimenti a luce continua e tre dark abbinati. Controlla gli SHA-256 integrali e degli header, il layout monocromatico UInt16, il modello 695A-M, gain 15, offset 132, binning 1×1, setpoint −10 °C, filtro e durata dei dark.

Le regioni assegnate agli impulsi devono essere disgiunte. Ogni regione usa la somma dei pixel dopo sottrazione del dark. I due riferimenti a luce continua forniscono intervalli indipendenti di risposta per tick. La loro intersezione è accettata solo con un limite positivo. Il calcolo include i limiti di fondo e di risposta previsti dalla policy e non ritaglia i pixel saturi. Il risolutore precedente usa le bande di segnale e di risposta per delimitare entrambi gli estremi della posa.

Il banco utilizza sei XISF sintetici a pieno formato. Il gate fissato a 250–1030 tick è stato ricondotto agli intervalli 248–252 e 1028–1032 tick. Nove controlli negativi coprono tra l'altro impronte alterate, regioni sovrapposte, saturazione, livello sotto il dark oltre il limite, filtro diverso, durate non abbinate, riferimenti incompatibili e soglie alterate. I rapporti definitivi coincidono byte per byte con SHA-256 63bab3ecc5964999e481151a94cb08100017f6b9007a3fc09e1c0fea8c63c3e4.

La verifica collega i file alla misura dichiarata. L'autenticazione del fotodiodo, la risposta ottica e i margini di fondo sulla 695A-M richiedono la qualifica fisica e il piano approvato. Nessuna acquisizione fisica, prova PixInsight o richiesta R4.

[Riferimento ottico a impulsi](../bkl051-f06-riferimento-ottico-impulsi-20261204/README.md)
