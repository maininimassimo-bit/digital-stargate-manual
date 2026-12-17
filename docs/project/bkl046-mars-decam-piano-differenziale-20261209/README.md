# BKL-046 MARS · Piano candidato per i tre ingressi Orion

Il piano fissa l'ordine del FITS Orion originale, della variante con gradiente e della variante con gradiente e due sorgenti. Per ciascun ingresso registra nome, lunghezza, SHA-256, geometria e cinque campioni. I tre punti ripresi dal piano originale controllano l'orientamento e due ulteriori punti coincidono con il centro delle sorgenti iniettate. Il collaudo ha rilevato che le due varianti hanno gli stessi valori ai punti storici, perciò la definizione finale usa anche i centri delle sorgenti.

La generazione verifica i checksum FITS, la stessa epoca e configurazione del rivelatore, e 1.089 coordinate WCS. Rilegge integralmente il pacchetto MARS DR2 disponibile su H: e confronta l'impronta con il piano storico. Il piano usa le stesse impostazioni MGC su tutti i bracci. I nomi di ingresso e di uscita restano relativi e saranno risolti dal launcher con la custodia del tentativo. Il collaudo verifica che il produttore accetti tutti e tre gli stadi e respinga lo scambio dell'impronta e la collisione fra uscite.

La definizione è pronta per revisione. Restano da vincolarla al piano di lancio, alla prenotazione R4 e alle operazioni di pubblicazione del padre. Per interpretare i modelli, il padre deve verificare l'allineamento, le unità native e la comune scala SPFC. Una risposta mancante o una scala indeterminata interrompe il confronto. Zero processi PixInsight avviati.

Per riprodurre, passare a `prepara.py` la cartella degli ingressi sul K: fisico, il file MARS, la directory Astropy/NumPy e un nuovo output. Eseguire `node collaudo.cjs` accanto al piano generato. [Produttore candidato](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/ed1989f6de99868daea22cb363b4b02c3807ba28)
