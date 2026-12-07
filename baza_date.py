# baza_date.py - tot ce tine de baza de date (SQLite, un singur fisier: buget.db)

import hashlib
import sqlite3

FISIER_BD = "buget.db"

CATEGORII = [
    "Chirie", "Utilitati", "Alimente", "Consumabile casa",
    "Sanatate", "Educatie", "Divertisment", "Dorinte",
]


def conectare():
    return sqlite3.connect(FISIER_BD)


def creeaza_tabele():
    con = conectare()
    con.execute("""CREATE TABLE IF NOT EXISTS utilizatori (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nume TEXT UNIQUE NOT NULL,
        parola TEXT NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS bugete (
        utilizator_id INTEGER, categorie TEXT, tinta REAL,
        PRIMARY KEY (utilizator_id, categorie))""")
    con.execute("""CREATE TABLE IF NOT EXISTS tranzactii (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        utilizator_id INTEGER, tip TEXT, categorie TEXT, suma REAL)""")
    # --- FAMILIE: o entitate separata, cu bugetele si tranzactiile ei ---
    con.execute("""CREATE TABLE IF NOT EXISTS familii (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nume TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS membri (
        utilizator_id INTEGER PRIMARY KEY, familie_id INTEGER)""")   # un utilizator e in cel mult o familie
    con.execute("""CREATE TABLE IF NOT EXISTS bugete_familie (
        familie_id INTEGER, categorie TEXT, tinta REAL,
        PRIMARY KEY (familie_id, categorie))""")
    con.execute("""CREATE TABLE IF NOT EXISTS tranzactii_familie (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        familie_id INTEGER, utilizator_id INTEGER, tip TEXT, categorie TEXT, suma REAL)""")
    con.commit()
    con.close()


def cripteaza(parola):
    # nu salvam parola in clar, ci un "hash" (amprenta) al ei
    return hashlib.sha256(parola.encode()).hexdigest()


# ---------------- LOGIN ----------------

def creeaza_cont(nume, parola):
    """Intoarce True daca s-a creat contul, False daca numele e deja luat."""
    con = conectare()
    try:
        con.execute("INSERT INTO utilizatori (nume, parola) VALUES (?, ?)",
                    (nume, cripteaza(parola)))
        con.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        con.close()


def login(nume, parola):
    """Intoarce id-ul utilizatorului daca datele sunt corecte, altfel None."""
    con = conectare()
    rand = con.execute("SELECT id FROM utilizatori WHERE nume = ? AND parola = ?",
                       (nume, cripteaza(parola))).fetchone()
    con.close()
    return rand[0] if rand else None


# ---------------- BUGETE PE CATEGORII ----------------

def seteaza_tinta(utilizator_id, categorie, suma):
    con = conectare()
    con.execute("INSERT OR REPLACE INTO bugete VALUES (?, ?, ?)",
                (utilizator_id, categorie, suma))
    con.commit()
    con.close()


def adauga_cheltuiala(utilizator_id, categorie, suma):
    con = conectare()
    con.execute("INSERT INTO tranzactii (utilizator_id, tip, categorie, suma) "
                "VALUES (?, 'cheltuiala', ?, ?)", (utilizator_id, categorie, suma))
    con.commit()
    con.close()


def situatie_bugete(utilizator_id):
    """Pentru fiecare categorie intoarce (categorie, tinta, cheltuit, ramas)."""
    con = conectare()
    rezultat = []
    for cat in CATEGORII:
        rand = con.execute("SELECT tinta FROM bugete WHERE utilizator_id = ? AND categorie = ?",
                           (utilizator_id, cat)).fetchone()
        tinta = rand[0] if rand else 0
        cheltuit = con.execute("SELECT COALESCE(SUM(suma), 0) FROM tranzactii "
                               "WHERE utilizator_id = ? AND categorie = ? AND tip = 'cheltuiala'",
                               (utilizator_id, cat)).fetchone()[0]
        rezultat.append((cat, tinta, cheltuit, tinta - cheltuit))
    con.close()
    return rezultat


# ---------------- BANII UTILIZATORULUI ----------------

def adauga_venit(utilizator_id, suma):
    con = conectare()
    con.execute("INSERT INTO tranzactii (utilizator_id, tip, categorie, suma) "
                "VALUES (?, 'venit', 'Venit', ?)", (utilizator_id, suma))
    con.commit()
    con.close()


def bani_disponibili(utilizator_id):
    """Venituri - cheltuieli - bani pusi in familie."""
    con = conectare()
    bani = con.execute("SELECT COALESCE(SUM(CASE WHEN tip = 'venit' THEN suma ELSE -suma END), 0) "
                       "FROM tranzactii WHERE utilizator_id = ?", (utilizator_id,)).fetchone()[0]
    con.close()
    return bani


# ---------------- FAMILIE ----------------

def familia_mea(utilizator_id):
    """Intoarce (id, nume) al familiei utilizatorului sau None daca nu are familie."""
    con = conectare()
    rand = con.execute("SELECT familii.id, familii.nume FROM familii "
                       "JOIN membri ON membri.familie_id = familii.id "
                       "WHERE membri.utilizator_id = ?", (utilizator_id,)).fetchone()
    con.close()
    return rand


def creeaza_familie(utilizator_id, nume_partener):
    """Face o familie din 2 utilizatori. Intoarce "" daca a mers, altfel textul erorii."""
    con = conectare()
    try:
        partener = con.execute("SELECT id FROM utilizatori WHERE nume = ?", (nume_partener,)).fetchone()
        if partener is None:
            return f"Nu exista utilizatorul {nume_partener}."
        partener_id = partener[0]
        if partener_id == utilizator_id:
            return "Nu poti face o familie cu tine insuti."
        if con.execute("SELECT 1 FROM membri WHERE utilizator_id IN (?, ?)",
                       (utilizator_id, partener_id)).fetchone():
            return "Unul dintre voi este deja intr-o familie."
        nume_meu = con.execute("SELECT nume FROM utilizatori WHERE id = ?", (utilizator_id,)).fetchone()[0]
        cursor = con.execute("INSERT INTO familii (nume) VALUES (?)", (f"{nume_meu} & {nume_partener}",))
        familie_id = cursor.lastrowid          # id-ul familiei abia create
        con.execute("INSERT INTO membri VALUES (?, ?)", (utilizator_id, familie_id))
        con.execute("INSERT INTO membri VALUES (?, ?)", (partener_id, familie_id))
        con.commit()
        return ""
    finally:
        con.close()


def depune_in_familie(utilizator_id, familie_id, suma):
    """Banii ies din contul utilizatorului si intra in familie. False daca nu are destui bani."""
    if suma > bani_disponibili(utilizator_id):
        return False
    con = conectare()
    con.execute("INSERT INTO tranzactii (utilizator_id, tip, categorie, suma) "
                "VALUES (?, 'depunere', 'Familie', ?)", (utilizator_id, suma))
    con.execute("INSERT INTO tranzactii_familie (familie_id, utilizator_id, tip, categorie, suma) "
                "VALUES (?, ?, 'depunere', 'Depunere', ?)", (familie_id, utilizator_id, suma))
    con.commit()
    con.close()
    return True


def bani_familie(familie_id):
    """Bani depusi de membri - cheltuielile familiei."""
    con = conectare()
    bani = con.execute("SELECT COALESCE(SUM(CASE WHEN tip = 'depunere' THEN suma ELSE -suma END), 0) "
                       "FROM tranzactii_familie WHERE familie_id = ?", (familie_id,)).fetchone()[0]
    con.close()
    return bani


def seteaza_tinta_familie(familie_id, categorie, suma):
    con = conectare()
    con.execute("INSERT OR REPLACE INTO bugete_familie VALUES (?, ?, ?)",
                (familie_id, categorie, suma))
    con.commit()
    con.close()


def adauga_cheltuiala_familie(familie_id, utilizator_id, categorie, suma):
    """Cheltuiala din banii familiei. False daca familia nu are destui bani."""
    if suma > bani_familie(familie_id):
        return False
    con = conectare()
    con.execute("INSERT INTO tranzactii_familie (familie_id, utilizator_id, tip, categorie, suma) "
                "VALUES (?, ?, 'cheltuiala', ?, ?)", (familie_id, utilizator_id, categorie, suma))
    con.commit()
    con.close()
    return True


def situatie_bugete_familie(familie_id):
    """La fel ca situatie_bugete, dar pentru familie: (categorie, tinta, cheltuit, ramas)."""
    con = conectare()
    rezultat = []
    for cat in CATEGORII:
        rand = con.execute("SELECT tinta FROM bugete_familie WHERE familie_id = ? AND categorie = ?",
                           (familie_id, cat)).fetchone()
        tinta = rand[0] if rand else 0
        cheltuit = con.execute("SELECT COALESCE(SUM(suma), 0) FROM tranzactii_familie "
                               "WHERE familie_id = ? AND categorie = ? AND tip = 'cheltuiala'",
                               (familie_id, cat)).fetchone()[0]
        rezultat.append((cat, tinta, cheltuit, tinta - cheltuit))
    con.close()
    return rezultat


def membri_familie(familie_id):
    """Pentru fiecare membru: (nume, cat a depus in familie, cat a cheltuit din banii familiei)."""
    con = conectare()
    rezultat = []
    for (uid, nume) in con.execute("SELECT utilizatori.id, utilizatori.nume FROM utilizatori "
                                   "JOIN membri ON membri.utilizator_id = utilizatori.id "
                                   "WHERE membri.familie_id = ?", (familie_id,)).fetchall():
        depus, cheltuit = con.execute(
            "SELECT COALESCE(SUM(CASE WHEN tip = 'depunere' THEN suma END), 0), "
            "       COALESCE(SUM(CASE WHEN tip = 'cheltuiala' THEN suma END), 0) "
            "FROM tranzactii_familie WHERE familie_id = ? AND utilizator_id = ?",
            (familie_id, uid)).fetchone()
        rezultat.append((nume, depus, cheltuit))
    con.close()
    return rezultat
