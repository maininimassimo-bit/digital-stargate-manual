# BKL-046 · Aggiornamento del file di conoscenza Orion–M20

Orion è stato confrontato sulle stesse sottotessere con DECam, SkyMapper e Pan-STARRS1. Nelle notti indipendenti Pan-STARRS1 riproduce al centro il segno del gradiente SkyMapper. La periferia resta sensibile alla notte e al modello del fondo. [Replica Pan-STARRS1](../orion-pan-starrs-replica-notti-20261203/README.md)

Sulle stesse esposizioni, il RAW DECam corretto per overscan e InstCal mostrano gradienti centrali quasi opposti. Bias e dome flat effettivi sono stati identificati, registrati e applicati. Il cambio persiste dopo il controllo della risposta spaziale e il residuo si ripete meglio quando i due spostamenti di puntamento sono allineati sul cielo. La differenza RAW meno InstCal concorda al centro con SkyMapper e Pan-STARRS1 soprattutto su grande scala. Restano da separare gli effetti dei singoli stadi della pipeline, compresi illuminazione e fondo. [Master effettivi](../orion-decam-registrazione-master-20261203/README.md) · [Dither](../orion-decam-residuo-dither-20261203/README.md) · [Riferimenti indipendenti](../orion-decam-residuo-riferimenti-20261203/README.md)

La matrice conserva **7 famiglie incomplete, 25 assi aperti e 19 criteri finali aperti**. La prenotazione MARS è ancora trattenuta e PixInsight risulta chiuso al controllo. Gli esiti M20 e i riferimenti alla riconciliazione restano nel [file di conoscenza precedente](../conoscenza-orion-m20-20261203/README.md). L'[estensione strutturata](BKL-046-CONOSCENZA-ORION-M20-v2.json) conserva i riferimenti e le impronte delle nuove evidenze.

