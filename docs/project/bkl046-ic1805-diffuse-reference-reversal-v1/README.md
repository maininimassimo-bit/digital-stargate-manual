# BKL-046 · Inversione della coppia nella stima del fondo di IC 1805

Ho riprodotto i 504 casi del controllo precedente, sulle 72 coppie già allineate a scala unitaria e con gli stessi sette profili positivi da 2 ADU. Ho poi cambiato il segno della differenza osservata, mantenendo positivo il profilo iniettato nello stesso punto. Il controllo conserva supporto, maschere, aperture e sei suddivisioni di verifica. È un’inversione sulla griglia già registrata. [Rapporto precedente](../bkl046-ic1805-diffuse-edge-location-v1/README.md) · [Protocollo](protocollo.json)

Nel verso originale 61 casi superano tutti e sei i controlli sui residui, contro 56 nel verso inverso. Solo 26 casi superano i controlli in entrambi i versi. Cambiano esito 65 casi, con 35 che scendono sotto il criterio e 30 che lo raggiungono dopo l’inversione. La variazione massima della perdita di flusso con il piano è 7,39 punti percentuali, per un filamento corto vicino a un angolo. In entrambi i versi zero casi rispettano insieme la tolleranza del 5% su flusso e forma, sia con offset sia con piano. [Riscontro](riscontro.json)

Le iniezioni riusano pose dello stesso campo e dipendono dalla registrazione fissata. I conteggi sono diagnostici e non rappresentano prove indipendenti su più acquisizioni. Gli assi DIFFUSE_BACKGROUND/1 e DIFFUSE_BACKGROUND/3 restano aperti.

