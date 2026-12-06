# BKL-051 F06 · Proposta di limite per il journal del processo padre

Nel trasporto installato il limite per una risposta di protocollo è distinto dall’ingombro cumulativo dei file di journal. La proposta applica un limite combinato ai byte registrati per comandi, stdout, stderr e ricevuta di uscita. Il valore predefinito da sottoporre a revisione è 64 MiB, inclusa una riserva di 512 byte per la ricevuta di uscita. La prenotazione dei byte avviene prima di accodare il lavoro di scrittura.

Quando la scrittura non rientra nel limite, il trasporto rifiuta i comandi successivi e conserva le scritture già accettate. Se il processo esce, la ricevuta ha una riserva separata. Il trasporto mantiene il processo sotto la custodia del flusso esistente. Un’esecuzione con un journal già presente viene respinta prima di collegare i listener.

Due esecuzioni con Node 24.22.3 hanno superato gli stessi 12 casi, inclusi cinque nuovi controlli sul limite, sulla riserva di uscita e sulla conservazione dei file preesistenti. Per riprodurre, copiare il modulo e i tre test in una directory NTFS locale e invocare `node --test` sui tre file. Le prove a limite ridotto usano dati sintetici.

Il limite copre i quattro file del trasporto. Il registro eventi del launcher, le acquisizioni grafiche, i temporanei e i file della camera richiedono un bilancio separato. Prima dell’integrazione servono un controllo d’ingresso del launcher sui journal preesistenti prima dell’avvio del padre e la revisione del valore operativo con una traccia reale. L’eseguibile installato conserva la propria impronta.
