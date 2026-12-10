# Sensibilità al campionamento e alla larghezza spettrale in M20

Riprodurre integralmente v496 dalle sette aperture MUSE/LVM fissate.
Per ciascuna coppia azzerare l'asse delle lunghezze d'onda al
centro Hα già misurato e interpolare linearmente sui multipli
di 0,25 Å nell'intersezione dei due intervalli. Non estrapolare
e rifiutare intervalli originali interni maggiori di 1,6 Å.

Stimare la larghezza Hα come radice del momento secondo attorno
al baricentro del flusso positivo residuo entro 4,5 Å, con retta
di continuo adattata fra 5,5 e 7 Å da ambo i lati. Per lo spettro
più stretto usare un kernel gaussiano normalizzato con varianza
pari alla differenza delle varianze osservate, troncato a quattro
sigma. Ritagliare la stessa fascia ai bordi in entrambi i bracci,
incluso quello ricampionato senza convoluzione. Se la differenza
finale dei momenti supera 0,10 Å, conservare l'esito come mancato
allineamento senza usarlo nel confronto fra larghezze.

Per ciascuna apertura ripetere le 18 perturbazioni appaiate e
confrontare i divari logaritmici di 6548/Hα, 6583/Hα e 6583/6548.
Riportare separatamente il trasferimento alla griglia comune e
la convoluzione. Il momento Hα include struttura e velocità
della sorgente e risposta strumentale. Il test è una sensibilità
alle larghezze osservate e non stima la funzione strumentale
indipendente, né l'incertezza dopo l'interpolazione.
