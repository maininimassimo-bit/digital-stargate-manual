# Regressione integrata per la perdita del custode R4

Il banco estende il collaudo R18 R2 fino alla perdita del custode dopo PREPARED. Esegue i due descrittori del client BKL-051 per verificare il coordinamento comune associato al rilievo ARB. Usa il launcher persistente, il custode e il padre originale come processi distinti su DSG-Shared, con firme effimere e un registro NTFS isolato.

Un processo indipendente misura l'apertura esclusiva del file di blocco prima dell'uscita del custode, dopo la sua uscita con il padre ancora vivo e dopo l'uscita del padre. Il banco richiede che il launcher respinga sia start sia il rilascio, che nessun comando aggiuntivo arrivi al padre e che i tre record restino identici byte per byte senza ricevuta di rilascio. Il wrapper vieta i sottoprocessi del padre. Il controllo riguarda la perdita già osservata del custode prima dell'invio del comando di avvio. Rimane distinto dall'intervallo tra l'ultimo controllo del custode e la creazione di un processo nativo da parte di Windows.

Il caso usa due descrittori BKL-051 e riguarda il contratto condiviso. La prova scientifica MARS BKL-046 usa un percorso distinto. Le firme di questo banco scadono con la replica e nessuna richiesta raggiunge il coordinatore canonico.

Per ripetere il collaudo su DSG-Shared, eseguire node collauda.cjs da questa directory con gli ingressi fissati nel banco. Richiede che il percorso temporaneo di composizione non sia già in uso.

## Riscontro di capacità per MARS v9

Il campione di sola lettura in capacita-mars-v9.json usa le funzioni available_memory, allocation_unit e tracked_output_bytes del controllore del piano v9. Su O: erano disponibili 337.469.440 byte a fronte di 698.503.168 byte richiesti per gli artefatti tracciati. RAM e commit liberi superavano i minimi a riposo. Il preflight richiede una nuova lettura da DSG-Shared prima di qualunque ammissione. Il campione sul volume K: misura lo spazio libero senza leggere il registro. Il collaudo SCM della sonda MARS resta da effettuare in una finestra amministrativa.
