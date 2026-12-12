# Iniezione di gradienti nelle differenze fra epoche ZTF

La prova aggiunge onde note alle differenze reali già proiettate sulle stesse coordinate di cielo. Il fit misura insieme un piano e l'ampiezza dell'onda. Direzione, fase e periodo dell'onda sono fissati dal test. Si usano due orientamenti, due fasi dell'onda, quattro posizioni della griglia e due divisioni spaziali fra stima e verifica. Le ampiezze iniettate sono 0, 1, 3 e 6 DN. Le note seguenti si riferiscono a 3 DN iniettati.

| Campo | Periodo / lato riquadro (px) | Max ampiezza apparente con iniezione zero (DN) | Incremento recuperato per iniezione di 3 DN | RMS migliore del solo piano, su 96 |
|---|---:|---:|---:|---:|
| Orion | 128 / 32 | 0,18 | 2,67–2,94 | 96 |
| Orion | 128 / 64 | 0,29 | 1,86–2,31 | 96 |
| Orion | 512 / 32 | 0,15 | 2,97–3,00 | 96 |
| Orion | 512 / 64 | 0,23 | 2,90–2,98 | 96 |
| M20 | 128 / 32 | 0,84 | 2,64–2,95 | 96 |
| M20 | 128 / 64 | 1,69 | 1,83–2,41 | 90 |
| M20 | 512 / 32 | 1,84 | 2,95–3,02 | 96 |
| M20 | 512 / 64 | 2,27 | 2,87–3,02 | 95 |

Per il periodo 128 px, i riquadri da 64 px attenuano il segnale anche quando l'orientamento è noto al fit. Con iniezione zero, nelle prove M20 a periodo 512 px l'onda riduce comunque l'RMS tenuto fuori dal fit in 52–54 casi su 96. Un RMS minore da solo non identifica un effetto MGC. Le prove riusano molte posizioni nelle stesse sei epoche e non stimano una probabilità di falso allarme o una soglia di accettazione nativa.

Due esecuzioni hanno prodotto SHA-256 9cf9d7d947813ce93fd6447b90d58ac9179aeacccbfd299a7a8fac418062fbed.

    python -B inietta-gradienti.py RADICE_ARCHIVIO DIRECTORY_EPOCHE nuovo-riscontro.json
