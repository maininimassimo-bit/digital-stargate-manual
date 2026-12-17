# BKL-046 · Ingressi statici delle quattro pose scientifiche A826

I quattro comandi storici muse_scibasic condividono 13 calibrazioni archiviate. Il pacchetto operativo contiene queste calibrazioni una sola volta e i quattro grezzi scientifici distinti. I 17 ingressi sono stati riletti dal TAR su H: e verificati singolarmente contro le impronte del grafo. L'archivio misura 11.717.724.160 byte e ha SHA-256 16a103bd4432af9c7aace46f02d640ab8e8df7795b04f874627b3feda37b77f6. L'archivio condiviso evita 31.007.257.920 byte di payload duplicato rispetto a quattro pacchetti separati.

Il manifesto conserva l'ordine delle 16 voci SOF di ogni posa e distingue le due uscite della ricetta del cielo, SKY_LINES e SKY_CONTINUUM, che restano dipendenze del grafo storico. La prova appaiata sul primo grezzo reale, limitata all'IFU 24, verifica se l'assenza di quelle due voci influenza la calibrazione di base nel runtime moderno. La variante senza modello ha terminato l'esecuzione; il confronto numerico con il controllo è ancora in corso. L'uso del modello del cielo in muse_scipost resta parte della ricostruzione completa.

Le quattro calibrazioni integrali non sono state ancora avviate. Il pacchetto blocca gli input statici e preserva la possibilità di aggiungere successivamente le due tabelle generate dal modello convergente.

[Protocollo di riduzione](../bkl046-30dor-a826-protocollo-replica-20261204/README.md)
