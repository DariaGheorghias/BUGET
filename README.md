# BUGET

Aplicație simplă în Python + Qt (PySide6): **login**, **buget pe categorii** și **familie**.

## Ce face
1. **Login** – creezi cont (nume + parolă) și te autentifici. Parola se salvează criptată (hash SHA-256).
2. **Bugete pe categorii** – 8 categorii: Chirie, Utilități, Alimente, Consumabile casă, Sănătate, Educație, Divertisment, Dorințe.
   - alegi categoria + suma → **Setează ținta** (limita pe categorie);
   - alegi categoria + suma → **Adaugă cheltuială**;
   - tabelul arată pentru fiecare categorie: **Țintă / Cheltuit / Rămas** (roșu dacă s-a depășit).
3. **Bani personali** – scrii suma → **Adaugă venit**. Aplicația arată **Bani disponibili** = venit − cheltuieli − bani puși în familie.
4. **Familie** – un grup de 2 utilizatori, cu bani, ținte și cheltuieli **separate** de cele personale.
   - **Familia mea** → prima dată scrii numele colegului de familie, iar familia se creează; după aceea se deschide fereastra familiei;
   - **Pune bani în familie** → banii ies din contul tău și intră în familie (doar cât ai disponibil);
   - în fereastra familiei: **Setează ținta** și **Adaugă cheltuială** pe categorii, din banii familiei (doar cât are familia);
   - se vede cât a depus și cât a cheltuit fiecare membru.

> Familia se vede de pe același calculator: ambii utilizatori folosesc același fișier `buget.db`.
> Ca să intri cu celălalt cont, închizi aplicația și o pornești din nou.

## Fișiere
| Fișier | Ce conține |
|---|---|
| `main.py` | pornește aplicația |
| `baza_date.py` | baza de date SQLite (`buget.db`): tabelele `utilizatori`, `bugete`, `tranzactii`, `familii`, `membri`, `bugete_familie`, `tranzactii_familie` + funcțiile de login, bugete, bani și familie |
| `interfata.py` | cele 3 ferestre Qt: `FereastraLogin`, `FereastraBuget` (personal) și `FereastraFamilie` |

## Instalare și pornire (terminal în VS Code, în folderul proiectului)
```
python -m venv .venv
.venv\Scripts\python -m pip install PySide6-Essentials
.venv\Scripts\python main.py
```
Fișierul `buget.db` se creează singur la prima pornire.
