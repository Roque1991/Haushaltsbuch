from haushaltsbuch.cli import main


def test_new_transaction_appears_in_list(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    assert main(["--file", file, "new", "-12.50", "groceries", "--date", "2026-12-01"]) == 0
    capsys.readouterr()

    assert main(["--file", file, "list"]) == 0
    output = capsys.readouterr().out
    assert "2026-12-01" in output and "-12.50" in output and "groceries" in output


def test_new_with_unknown_category_returns_exit_code_1(tmp_path, capsys):
    file = str(tmp_path / "book.json")
    assert main(["--file", file, "new", "5", "unknown"]) == 1
    assert "Error" in capsys.readouterr().err
