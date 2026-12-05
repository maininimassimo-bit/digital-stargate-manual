# BKL-051 F06 · Verifica del rifiuto all'ingresso della candidata M51

Sono stati riletti il soggetto M51, i 24 componenti del launcher e i quattro file di bootstrap collegati al soggetto. Le fixture v10 sono state adattate al pacchetto della candidata e completate con due casi specifici. Le due repliche producono lo stesso riscontro per sei prove.

Il descrittore valido della replica lega correttamente il comando Python e i relativi input. Il wrapper di ingresso rifiuta il segnaposto di trust della candidata anche quando la sua impronta coincide. Rifiuta anche il soggetto di revisione precedente, un'impronta di descrittore errata, un soggetto artefatto e la modifica dei byte del piano o del verbale RQ. Nei casi con trust segnaposto e soggetto precedente il comando termina senza preflight, con cartelle di esecuzione e registro delle concessioni vuote.

L'ingresso operativo deve ancora essere legato a un trust di produzione attestato e ai verbali ARB e RQ del soggetto definitivo. L'attestazione deve collegare quattro chiavi pubbliche Ed25519 distinte ad ARB, RQ, Owner e supervisore. La verifica del formato e dell'impronta del trust è separata dall'attestazione delle identità. Il registro R4 canonico non è stato contattato e PixInsight non è stato avviato.
