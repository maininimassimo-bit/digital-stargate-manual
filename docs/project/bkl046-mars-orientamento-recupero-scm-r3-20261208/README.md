# Recupero della replica SCM R3

Il journal registra l'intenzione in esclusiva e sincronizza il record prima della mutazione prevista. La decisione di recupero ammette la rimozione soltanto per il nome derivato da ruolo e nonce, con account virtuale esatto e ImagePath riconciliato con un'intenzione gia registrata. Non ripete avvii. Il collaudo ha esercitato dodici scenari con stati SCM simulati, inclusi registrazione incompleta, cambio fase interrotto e record troncato.

La custodia verifica identita del volume e dell'oggetto NTFS, proprietario e DACL. La primitiva nativa elimina soltanto tramite il medesimo handle che conferma l'identita e rifiuta reparse point e file con piu hard link. La prova su NTFS nella VM ha esercitato sei scenari, incluso il rifiuto di un file sostituito allo stesso percorso e la conservazione di un file estraneo.

Questi componenti isolati sono destinati alla variante dell'installatore bloccata da ARB. Non provano la ripresa dell'installatore dopo un arresto reale o l'attribuzione dell'intero albero di replica. Occorrono integrazione, prove di interruzione reali e nuovo ARB prima di usare la variante con SCM.
