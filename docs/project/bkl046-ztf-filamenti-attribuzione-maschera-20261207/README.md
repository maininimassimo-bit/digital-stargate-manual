# ZTF · Flusso del filamento e contributo della maschera delle altre notti

La verifica accoppia le iniezioni distribuite sulle quattro notti e le iniezioni presenti solo nelle tre notti usate per costruire la maschera. Per maschera fissata, il residuo del fit affine è lineare nei livelli. Sottraendo il cambiamento generato dalla maschera sulla notte senza iniezione, si ottiene la risposta al solo filamento con la nuova maschera. Il confronto verifica le modifiche della maschera, conserva la normalizzazione alla stessa iniezione pixel e riconcilia la somma delle componenti.

| Campo | Esiti misurati / esclusi | Entro il 5% apparente → fuori dopo attribuzione | Fuori → entro | Inversioni del verso della variazione rispetto alla maschera originale |
| --- | ---: | ---: | ---: | ---: |
| Cigno | 48 / 0 | 5 | 3 | 11 |
| M20 | 32 / 16 | 0 | 0 | 0 |
| Orione | 32 / 16 | 0 | 6 | 15 |

L'ampiezza massima della componente imputabile al cambio del fondo è 15,21% del flusso controfattuale in Orione, 11,36% in Cigno e 2,49% in M20. In Cigno, la sola risposta del filamento rispetta la soglia in 28 casi su 48, contro 30 nel rapporto apparente. La soglia del 5% è applicata al flusso in apertura. La forma del profilo e il trasferimento ad altre notti e alla prova PixInsight nativa restano da verificare.

Per riprodurre, passare ad attribuisci.py il rapporto delle maschere, il rapporto del controllo con le sole notti donatrici e il riscontro del Cigno in quell'ordine. Due esecuzioni hanno restituito lo stesso JSON.
