"""casa.py: os nomes dos arquivos e pastas da família, trocados pelo .genealogia.json. As famílias são inventadas."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "ferramentas"))
import casa  # noqa: E402

NOMES = {"arvore": "tree", "dados": "data", "evidencias": "evidence", "entrada": "inbox",
         "arquivos.csv": "files.csv", "nomes.csv": "names.csv", "copias.csv": "backups.csv", "voltou": "restored"}


class ComPasta(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.base = Path(t.name).resolve()
        self.casa = self.base / "minha-familia"
        self.casa.mkdir()

    def config(self, conteudo):
        texto = conteudo if isinstance(conteudo, str) else json.dumps(conteudo)
        (self.casa / casa.CONFIG).write_text(texto, "utf-8")


class Nomes(ComPasta):
    def test_sem_o_arquivo_ou_vazio_nada_muda(self):
        for _ in range(2):
            self.assertEqual(casa.nome("nomes.csv", self.casa), "nomes.csv")
            self.assertEqual(casa.caminho("arvore", "dados", casa=self.casa), self.casa / "arvore" / "dados")
            self.config("")

    def test_com_o_arquivo_troca_os_nomes(self):
        self.config({"nomes": NOMES})
        self.assertEqual(casa.nome("nomes.csv", self.casa), "names.csv")
        self.assertEqual(casa.nome("buscas.csv", self.casa), "buscas.csv", "o que não foi dito fica igual")
        self.assertEqual(casa.caminho("arvore", "dados", casa=self.casa), self.casa / "tree" / "data")

    def test_arquivo_mudado_e_lido_de_novo(self):
        self.assertEqual(casa.nome("fotos", self.casa), "fotos")
        self.config({"nomes": {"fotos": "photos"}})
        self.assertEqual(casa.nome("fotos", self.casa), "photos")

    def test_acha_a_pasta_da_familia_por_dentro_dela(self):
        self.config({"nomes": NOMES})
        self.assertEqual(casa.de(self.casa / "tree" / "data"), self.casa)
        self.assertEqual(casa.de(self.base / "outra"), self.base / "outra")

    def test_json_estragado(self):
        for ruim in ("{nomes:", "[1]", '{"nomes": []}'):
            self.config(ruim)
            with self.assertRaises(SystemExit) as c:
                casa.mapa(self.casa)
            self.assertIn(casa.CONFIG, c.exception.code, ruim)

    def test_nome_que_sairia_da_pasta(self):
        for ruim in ("../fora", "a/b", "a\\b", "..", ".", "", "/tmp/x", 3):
            self.config({"nomes": {"evidencias": ruim}})
            with self.assertRaises(SystemExit, msg=repr(ruim)) as c:
                casa.mapa(self.casa)
            self.assertIn("não serve", c.exception.code)


class NasFerramentas(ComPasta):
    """Os scripts de verdade, numa cópia do projeto, para que o padrão seja a minha-familia de teste."""

    def setUp(self):
        super().setUp()
        shutil.copytree(RAIZ / "ferramentas", self.base / "ferramentas", ignore=shutil.ignore_patterns("__pycache__"))
        self.config({"nomes": NOMES})

    def roda(self, script, *args, cwd=None):
        r = subprocess.run([sys.executable, "-I", "-B", str(self.base / "ferramentas" / script), *map(str, args)],
                           capture_output=True, encoding="utf-8", timeout=60, cwd=cwd or self.base)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def guarda(self, *mais):
        papel = self.casa / "inbox" / "IMG_1.jpg"
        papel.parent.mkdir(exist_ok=True)
        papel.write_bytes(b"papel inventado")
        return self.roda("arquivos.py", "guardar", papel, "--ano", "1871", "--tipo", "casamento", "--de", "Bento Jatobá", *mais)

    def test_guardar_usa_a_pasta_e_o_indice_trocados(self):
        self.guarda()
        self.assertTrue((self.casa / "evidence" / "1871_casamento_bento-jatoba.jpg").is_file())
        self.assertIn("evidence/1871_casamento_bento-jatoba.jpg", (self.casa / "files.csv").read_text("utf-8-sig"))
        self.assertFalse((self.casa / "evidencias").exists())
        self.assertFalse((self.casa / "arquivos.csv").exists())
        ver = self.roda("arquivos.py", "ver")
        self.assertIn("1 papéis guardados, 1 no índice.", ver)
        self.assertNotIn("FORA DO ÍNDICE", ver)

    def test_pasta_pelo_nome_de_costume_ou_pelo_trocado(self):
        for pasta in ("evidencias", "evidence"):
            self.guarda("--pasta", pasta, "--titulo", pasta)
            self.assertTrue((self.casa / "evidence" / f"1871_casamento_{pasta}.jpg").is_file(), pasta)
            (self.casa / "evidence" / f"1871_casamento_{pasta}.jpg").unlink()

    def test_anotar_grava_na_lista_trocada(self):
        self.roda("nomes.py", "anotar", "Rita Curió", "--nasceu", "1850", "--morreu", "1920")
        self.assertIn("Rita Curió", (self.casa / "names.csv").read_text("utf-8-sig"))
        self.assertFalse((self.casa / "nomes.csv").exists())

    def test_copia_usa_os_nomes_trocados(self):
        self.roda("nomes.py", "anotar", "Rita Curió", "--nasceu", "1850", "--morreu", "1920")
        with tempfile.TemporaryDirectory() as fora:  # a cópia não pode ficar dentro do projeto
            self.roda("copia.py", "guardar", "--em", Path(fora) / "pen")
            self.assertTrue((self.casa / "backups.csv").is_file())
            self.assertIn("names.csv", self.roda("copia.py", "voltar", "--so", "nomes.csv"))
        self.assertEqual(len(list((self.casa / "restored").rglob("names.csv"))), 1)

    def test_pagina_da_arvore(self):
        dados = self.casa / "tree" / "data"
        shutil.copytree(RAIZ / "exemplo" / "arvore" / "dados", dados)
        self.roda("arvore/monta.py", cwd=dados.parent)
        self.assertTrue((dados.parent / "arvore.html").is_file())


if __name__ == "__main__":
    unittest.main()
