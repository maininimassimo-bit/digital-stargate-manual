# Qualifica ACL del bootstrap MARS su una replica NTFS

Su DSG-Shared, la replica temporanea del bootstrap v494 ha ricevuto la proprieta BUILTIN\Administrators e le DACL protette previste dalla policy v431. Il verificatore v459 ha riletto 866 descrittori da handle e verificato 804 file. Una concessione di scrittura del servizio sul runtime e stata respinta. Il ripristino della regola prevista ha riportato un esito identico.

La replica e stata rimossa al termine. Il collaudo ha usato il token amministrativo solo nello spazio temporaneo. Il contenitore e il servizio di produzione non sono stati modificati. Lo scambio sotto lock e le revisioni di deployment restano da qualificare.