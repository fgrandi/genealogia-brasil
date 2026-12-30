"""A pasta da família e os nomes do que há dentro dela.

Cada pessoa pode dar outros nomes aos arquivos e pastas de minha-familia/. Para isso, grave na própria pasta o arquivo
.genealogia.json, que diz o nome de costume e o nome de verdade:

  {"nomes": {"nomes.csv": "names.csv", "evidencias": "evidence"}}

Sem o arquivo, vale tudo como sempre. Os scripts pedem os caminhos aqui, sempre pelo nome de costume.
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CASA = RAIZ / "minha-familia"
CONFIG = ".genealogia.json"
_lidos = {}  # {arquivo: (hora e tamanho, nomes)}


def mapa(casa=CASA):
    """{nome de costume: nome de verdade} do .genealogia.json desta pasta. Vazio quando não há o arquivo."""
    arquivo = Path(casa) / CONFIG
    try:
        s = arquivo.stat()
    except (FileNotFoundError, NotADirectoryError):
        return {}
    except OSError as erro:
        sys.exit(f"Não consegui ler {arquivo}: {erro.strerror or erro}")
    marca = (s.st_mtime_ns, s.st_size)
    if _lidos.get(arquivo, (None,))[0] != marca:  # mudou, ou é a primeira vez
        _lidos[arquivo] = (marca, _le(arquivo))
    return _lidos[arquivo][1]


def _le(arquivo):
    try:
        texto = arquivo.read_text("utf-8-sig")
        dados = json.loads(texto) if texto.strip() else {}
    except (OSError, ValueError) as erro:
        sys.exit(f"Não entendi {arquivo}, que precisa ser um JSON em UTF-8: {erro}")
    nomes = dados.get("nomes", {}) if isinstance(dados, dict) else None
    if not isinstance(nomes, dict):
        sys.exit(f'Não entendi {arquivo}. O formato é {{"nomes": {{"nomes.csv": "names.csv"}}}}')
    for antes, agora in nomes.items():
        # só um nome: barra ou ".." levariam para fora da pasta da família
        if not isinstance(agora, str) or agora.strip() in ("", ".") or any(x in agora for x in ("/", "\\", "..", "\0")):
            sys.exit(f"Em {arquivo}, o nome dado a \"{antes}\" não serve: {agora!r}. Escreva só o nome, sem barra e sem \"..\".")
    return nomes


def nome(padrao, casa=CASA):
    """O nome de verdade de um arquivo ou pasta da família."""
    return mapa(casa).get(padrao, padrao)


def caminho(*partes, casa=CASA):
    """caminho("arvore", "dados") é a pasta dos dados, com os nomes desta família."""
    nomes = mapa(casa)
    return Path(casa).joinpath(*(nomes.get(p, p) for p in partes))


def de(dentro):
    """A pasta da família em que está este caminho: a primeira, dele para cima, que tem o .genealogia.json.

    Serve para quem recebe só a pasta dos dados ou a lista. Não achou? Devolve o próprio caminho, onde os nomes são os de costume."""
    dentro = Path(dentro).resolve()
    return next((p for p in (dentro, *dentro.parents) if (p / CONFIG).is_file()), dentro)
