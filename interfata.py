# interfata.py - ferestrele aplicatiei (Qt / PySide6)

from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QHBoxLayout, QHeaderView, QInputDialog, QLabel,
                               QLineEdit, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

import baza_date


# ---------- 2 functii ajutatoare, folosite de ambele ferestre de buget ----------

def tabel_categorii():
    """Tabelul gol cu cele 8 categorii."""
    tabel = QTableWidget(len(baza_date.CATEGORII), 4)
    tabel.setHorizontalHeaderLabels(["Categorie", "Tinta", "Cheltuit", "Ramas"])
    tabel.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)  # coloane late
    return tabel


def umple_tabel(tabel, situatie):
    """Pune in tabel randurile (categorie, tinta, cheltuit, ramas). Intoarce textul cu totalurile."""
    for rand, (cat, tinta, cheltuit, ramas) in enumerate(situatie):
        valori = [cat, f"{tinta:.2f}", f"{cheltuit:.2f}", f"{ramas:.2f}"]
        for coloana, text in enumerate(valori):
            tabel.setItem(rand, coloana, QTableWidgetItem(text))
        if ramas < 0:   # buget depasit -> rosu
            tabel.item(rand, 3).setForeground(QColor("red"))
    total_tinta = sum(r[1] for r in situatie)
    total_cheltuit = sum(r[2] for r in situatie)
    return f"Total tinta: {total_tinta:.2f} lei   |   Total cheltuit: {total_cheltuit:.2f} lei"


class FereastraLogin(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Buget - Login")

        self.camp_nume = QLineEdit()
        self.camp_nume.setPlaceholderText("Nume utilizator")
        self.camp_parola = QLineEdit()
        self.camp_parola.setPlaceholderText("Parola")
        self.camp_parola.setEchoMode(QLineEdit.Password)   # afiseaza ****

        buton_login = QPushButton("Login")
        buton_cont = QPushButton("Cont nou")
        buton_login.clicked.connect(self.login)
        buton_cont.clicked.connect(self.cont_nou)

        layout = QVBoxLayout(self)
        layout.addWidget(self.camp_nume)
        layout.addWidget(self.camp_parola)
        layout.addWidget(buton_login)
        layout.addWidget(buton_cont)

    def cont_nou(self):
        nume, parola = self.camp_nume.text().strip(), self.camp_parola.text()
        if not nume or not parola:
            QMessageBox.warning(self, "Eroare", "Completeaza numele si parola.")
        elif baza_date.creeaza_cont(nume, parola):
            QMessageBox.information(self, "OK", "Cont creat. Acum apasa Login.")
        else:
            QMessageBox.warning(self, "Eroare", "Numele exista deja.")

    def login(self):
        uid = baza_date.login(self.camp_nume.text().strip(), self.camp_parola.text())
        if uid is None:
            QMessageBox.warning(self, "Eroare", "Nume sau parola gresita.")
            return
        self.fereastra_buget = FereastraBuget(uid, self.camp_nume.text().strip())
        self.fereastra_buget.show()
        self.close()


class FereastraBuget(QWidget):
    """Bugetul PERSONAL al utilizatorului."""

    def __init__(self, utilizator_id, nume):
        super().__init__()
        self.uid = utilizator_id
        self.setWindowTitle(f"Buget - {nume}")
        self.resize(600, 450)

        self.tabel = tabel_categorii()

        # randul 1: categorie + suma + tinta / cheltuiala
        self.alege_categorie = QComboBox()
        self.alege_categorie.addItems(baza_date.CATEGORII)
        self.suma = QDoubleSpinBox()
        self.suma.setMaximum(1_000_000)
        buton_tinta = QPushButton("Seteaza tinta")
        buton_cheltuiala = QPushButton("Adauga cheltuiala")
        buton_tinta.clicked.connect(self.seteaza_tinta)
        buton_cheltuiala.clicked.connect(self.adauga_cheltuiala)

        rand1 = QHBoxLayout()
        for w in (self.alege_categorie, self.suma, buton_tinta, buton_cheltuiala):
            rand1.addWidget(w)

        # randul 2: venit + familie (folosesc aceeasi suma de mai sus)
        buton_venit = QPushButton("Adauga venit")
        buton_familie = QPushButton("Familia mea")
        buton_venit.clicked.connect(self.adauga_venit)
        buton_familie.clicked.connect(self.deschide_familia)

        rand2 = QHBoxLayout()
        rand2.addWidget(buton_venit)
        rand2.addWidget(buton_familie)

        self.total = QLabel()
        self.bani = QLabel()
        layout = QVBoxLayout(self)
        layout.addWidget(self.tabel)
        layout.addWidget(self.total)
        layout.addWidget(self.bani)
        layout.addLayout(rand1)
        layout.addLayout(rand2)

        self.actualizeaza()

    def seteaza_tinta(self):
        baza_date.seteaza_tinta(self.uid, self.alege_categorie.currentText(), self.suma.value())
        self.actualizeaza()

    def adauga_cheltuiala(self):
        if self.suma.value() <= 0:
            QMessageBox.warning(self, "Eroare", "Suma trebuie sa fie mai mare ca 0.")
            return
        baza_date.adauga_cheltuiala(self.uid, self.alege_categorie.currentText(), self.suma.value())
        self.actualizeaza()

    def adauga_venit(self):
        if self.suma.value() <= 0:
            QMessageBox.warning(self, "Eroare", "Suma trebuie sa fie mai mare ca 0.")
            return
        baza_date.adauga_venit(self.uid, self.suma.value())
        self.actualizeaza()

    def deschide_familia(self):
        familie = baza_date.familia_mea(self.uid)
        if familie is None:   # nu are familie -> o cream acum
            partener, ok = QInputDialog.getText(self, "Familie noua",
                                                "Numele utilizatorului cu care faci familie:")
            if not ok or not partener.strip():
                return
            eroare = baza_date.creeaza_familie(self.uid, partener.strip())
            if eroare:
                QMessageBox.warning(self, "Eroare", eroare)
                return
            familie = baza_date.familia_mea(self.uid)
        familie_id, nume_familie = familie
        self.fereastra_familie = FereastraFamilie(familie_id, nume_familie, self.uid, self)
        self.fereastra_familie.show()

    def actualizeaza(self):
        """Reciteste datele din baza de date si le pune in tabel."""
        self.total.setText(umple_tabel(self.tabel, baza_date.situatie_bugete(self.uid)))
        self.bani.setText(f"Bani disponibili (venit - cheltuieli - pusi in familie): "
                          f"{baza_date.bani_disponibili(self.uid):.2f} lei")


class FereastraFamilie(QWidget):
    """Bugetul FAMILIEI: bani, tinte si cheltuieli separate de cele personale."""

    def __init__(self, familie_id, nume_familie, utilizator_id, fereastra_personala):
        super().__init__()
        self.fid = familie_id
        self.uid = utilizator_id
        self.fereastra_personala = fereastra_personala   # ca sa o actualizam dupa o depunere
        self.setWindowTitle(f"Familie - {nume_familie}")
        self.resize(600, 450)

        self.tabel = tabel_categorii()

        self.alege_categorie = QComboBox()
        self.alege_categorie.addItems(baza_date.CATEGORII)
        self.suma = QDoubleSpinBox()
        self.suma.setMaximum(1_000_000)
        buton_tinta = QPushButton("Seteaza tinta")
        buton_cheltuiala = QPushButton("Adauga cheltuiala")
        buton_depune = QPushButton("Pune bani in familie")
        buton_tinta.clicked.connect(self.seteaza_tinta)
        buton_cheltuiala.clicked.connect(self.adauga_cheltuiala)
        buton_depune.clicked.connect(self.depune)

        jos = QHBoxLayout()
        for w in (self.alege_categorie, self.suma, buton_tinta, buton_cheltuiala, buton_depune):
            jos.addWidget(w)

        self.total = QLabel()
        self.bani = QLabel()
        self.membri = QLabel()
        layout = QVBoxLayout(self)
        layout.addWidget(self.tabel)
        layout.addWidget(self.total)
        layout.addWidget(self.bani)
        layout.addWidget(self.membri)
        layout.addLayout(jos)

        self.actualizeaza()

    def seteaza_tinta(self):
        baza_date.seteaza_tinta_familie(self.fid, self.alege_categorie.currentText(), self.suma.value())
        self.actualizeaza()

    def adauga_cheltuiala(self):
        if self.suma.value() <= 0:
            QMessageBox.warning(self, "Eroare", "Suma trebuie sa fie mai mare ca 0.")
        elif not baza_date.adauga_cheltuiala_familie(self.fid, self.uid,
                                                     self.alege_categorie.currentText(), self.suma.value()):
            QMessageBox.warning(self, "Eroare", "Familia nu are destui bani.")
        self.actualizeaza()

    def depune(self):
        if self.suma.value() <= 0:
            QMessageBox.warning(self, "Eroare", "Suma trebuie sa fie mai mare ca 0.")
        elif not baza_date.depune_in_familie(self.uid, self.fid, self.suma.value()):
            QMessageBox.warning(self, "Eroare", "Nu ai destui bani disponibili. Adauga intai un venit.")
        self.actualizeaza()
        self.fereastra_personala.actualizeaza()   # si banii personali s-au schimbat

    def actualizeaza(self):
        self.total.setText(umple_tabel(self.tabel, baza_date.situatie_bugete_familie(self.fid)))
        self.bani.setText(f"Bani in familie (depusi - cheltuiti): {baza_date.bani_familie(self.fid):.2f} lei")
        text = "Membri:"
        for nume, depus, cheltuit in baza_date.membri_familie(self.fid):
            text += f"\n   {nume}: a depus {depus:.2f} lei, a cheltuit {cheltuit:.2f} lei"
        self.membri.setText(text)
