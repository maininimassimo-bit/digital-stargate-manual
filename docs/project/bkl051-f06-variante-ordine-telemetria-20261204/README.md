# BKL-051 F06 — collaudo di laboratorio della sequenza corretta per ordine

La variante deriva dagli otto blocchi individuati nell’audit di identificabilità, quattro per sessione. In ogni blocco interessato si invertono entrambe le durate, precedente e obiettivo. Restano così gli stessi bracci di pausa e di cambio durata, gli stessi ID di sessione e blocco e gli stessi controlli di riconnessione. Il JSON e il CSV di laboratorio sono separati dagli ingressi operativi. Il CSV originario conserva la sua impronta. La variante richiede che l’analisi includa gli effetti di ordine descritti nell’audit.

Il collaudo crea **240 XISF sintetici** con la geometria prevista e cinque documenti sorgente sintetici. Esegue i controlli già fissati di telemetria, associazione del CSV, orario, configurazione, header e SHA-256 integrale. I **48 slot con durata diversa** concordano con il nuovo CSV e con la telemetria sintetica. Lo scarto fra l’orario degli header e la telemetria è 0 ms nel banco.

Sono verificati sette rifiuti. L’ingresso ufficiale respinge il nuovo JSON e il legatore respinge il nuovo CSV perché le impronte operative sono ancora quelle originali. I verificatori rifiutano anche una telemetria della variante presentata con le durate precedenti, lo scambio dell’ordine dei blocchi, l’orario difforme nell’header, l’impronta XISF errata e lo scambio dei log di sessione.

Il collaudo esercita la struttura e il legame degli ingressi in una directory temporanea locale. Gli XISF sono sintetici e contengono una matrice vuota. Non sono stati verificati camera, monitor ed effetti fisici. Le due repliche del rapporto coincidono su K:. Restano la revisione del piano operativo e dell’analisi con correzione per l’ordine, le acquisizioni reali e i passaggi R4 previsti.

[Audit di identificabilità rispetto all’ordine](../bkl051-f06-identificabilita-ordine-acquisizione-20261204/README.md)
