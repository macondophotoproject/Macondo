# Macondo Photo Project

Il sito è pubblicato con GitHub Pages dal branch `main`.

Non si modificano i file `.html` a mano: li scrive `build.py` a partire dalle foto e dai testi.

## Dove vanno le cose

| Cosa | Dove |
|---|---|
| Foto di un progetto | `photos/projects/<cartella>/`, in ordine di nome: `01-...jpg`, `02-...jpg` |
| Titolo, anno e testo di un progetto | `content/projects/<numero>-<nome>.txt` (il numero decide l'ordine) |
| Foto d'archivio | `photos/archive/<anno>/<mese>/`, per esempio `photos/archive/2012/05/` |
| Foto di copertina di un anno | `content/archive.txt` |
| Poesie e testi | `content/words/<numero>-<nome>.txt`, l'eventuale foto in `photos/words/` |
| Foto della home | `content/home.txt`, un percorso per riga, nell'ordine in cui scorrono; anche dall'archivio, per esempio `archive/2012/05/chair.jpg` |
| Biography e Contact | `content/biography.html`, `content/contact.html` |

Le foto si descrivono nella terza parte del file di un progetto (dopo il secondo `---`), una per riga:

    01-chair.jpg | Descrizione per chi non vede la foto | Didascalia sotto la foto | 50% 100%

Didascalia e taglio sono facoltativi. Il taglio vale solo per la miniatura: aprendo la foto la si vede intera.

Le copertine hanno tutte la stessa forma, quindi vengono tagliate: `crop: 50% 100%` nel file del progetto (o in `content/archive.txt` per gli anni) dice quale parte tenere, prima da sinistra a destra e poi dall'alto in basso.

Un progetto con `draft: yes` ha la sua pagina ma non compare nel sito. Attenzione: il repository è pubblico, quindi le foto caricate qui si possono comunque trovare.

## Aggiornare

    pip3 install pillow      # solo la prima volta
    python3 build.py

Il programma riduce le foto a 2000 px sul posto (usare copie esportate, mai gli originali), toglie i dati GPS, crea le miniature e riscrive le pagine. Poi Commit e Push.

Le foto con nome `sample-...` e i testi "di prova" sono segnaposto.
