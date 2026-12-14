from haushaltsbuch.cli import main


def test_neu_und_liste(tmp_path, capsys):
    datei = str(tmp_path / "buch.json")
    assert main(["--datei", datei, "neu", "-12.50", "lebensmittel", "--datum", "2026-12-01"]) == 0
    capsys.readouterr()

    assert main(["--datei", datei, "liste"]) == 0
    ausgabe = capsys.readouterr().out
    assert "2026-12-01" in ausgabe and "-12.50" in ausgabe and "lebensmittel" in ausgabe


def test_neu_mit_ungueltiger_kategorie_liefert_fehlercode(tmp_path, capsys):
    datei = str(tmp_path / "buch.json")
    assert main(["--datei", datei, "neu", "5", "unbekannt"]) == 1
    assert "Fehler" in capsys.readouterr().err
