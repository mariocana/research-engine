"""I comandi che restano: il muro sulle fonti e la lettura del registro congelato."""
import ricerca.cli as cli


def test_le_fonti_senza_misure_nostre_passano(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "IDEE", tmp_path)
    (tmp_path / "x" / "fonti").mkdir(parents=True)
    (tmp_path / "x" / "fonti" / "a.md").write_text("Un paper che parla di flussi.\n")
    a = type("A", (), {"id": "x"})()
    cli.cmd_fonti(a)
    assert "nessuna nostra misura" in capsys.readouterr().out
