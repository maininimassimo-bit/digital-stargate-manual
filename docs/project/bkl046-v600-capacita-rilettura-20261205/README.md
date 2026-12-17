# BKL-046, capacita della VM per rileggere il corpus v600

Il manifest intermedio fissa 81 asset per 27.582.310.714 byte. Il piu grande e 1.073.741.824 byte. Numero di asset e dimensione massima rientrano nei vincoli GitHub Releases. La precedente ricostruzione locale verificava 10.180 oggetti e 11.839 alias. [Documentazione GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)

Nella VM, il volume fisico H: montato come U: disponeva di 3.473.754.087.424 byte liberi. Un file di prova e stato scritto, aperto tramite un hard link con la stessa identita e verificato per SHA-256 prima della rimozione. Il verificatore di consegna puo cosi usare per la ricostruzione gli stessi file che scarichera, senza una seconda copia completa. Anche C: ha superato la prova sul file, con 13.117.331.142 byte residui stimati dopo il solo download. O: ha 5.948.092.416 byte liberi, insufficienti per il download completo.

Il riscontro H: vale per la mappatura e il contesto Windows della prova. Prima di un download effettivo si deve ripetere la verifica di capacita dalla stessa sessione che eseguira la rilettura. La misura di spazio residuo non include le scritture future o concorrenti. Il trasferimento completo e il successivo riscontro da una release richiedono una destinazione e un perimetro di distribuzione approvati.

    python -I -S -B preflight.py KIT_CONSEGNA_ZIP DIRECTORY_H DIRECTORY_C nuovo-riscontro.json
