"""Localiza o Stripe CLI e grava o segredo do webhook no .env.

No Windows, o terminal só enxerga um programa instalado depois de abrir se o PATH da janela
tiver sido atualizado. Quando o terminal (ou o PyCharm) já estava aberto na hora da
instalação, o comando não é reconhecido, mesmo com o programa instalado. Por isso
procuramos o stripe.exe também nas pastas onde o winget instala os programas.
"""
import os
import re
import shutil
import socket
from pathlib import Path
from typing import Callable, List, Mapping, Optional

_WHSEC = re.compile(r"whsec_[A-Za-z0-9_]+")


def _procurar(raiz: Path) -> List[str]:
    if not raiz.is_dir():
        return []
    return [str(p) for p in raiz.rglob("stripe.exe") if p.is_file()]


def candidatos(ambiente: Mapping[str, str]) -> List[str]:
    """Caminhos possíveis do stripe.exe instalado pelo winget, em ordem de preferência."""
    achados: List[str] = []
    local = ambiente.get("LOCALAPPDATA")
    if local:
        base = Path(local) / "Microsoft" / "WinGet"
        atalho = base / "Links" / "stripe.exe"
        if atalho.is_file():
            achados.append(str(atalho))
        achados.extend(_procurar(base / "Packages"))
    programas = ambiente.get("ProgramFiles")
    if programas:
        achados.extend(_procurar(Path(programas) / "WinGet" / "Packages"))
    return achados


def localizar_stripe(
    ambiente: Optional[Mapping[str, str]] = None,
    which: Callable[[str], Optional[str]] = shutil.which,
) -> Optional[str]:
    """Devolve o caminho do stripe: primeiro pelo PATH, depois pelas pastas do winget."""
    no_path = which("stripe")
    if no_path:
        return no_path
    encontrados = candidatos(os.environ if ambiente is None else ambiente)
    return encontrados[0] if encontrados else None


def extrair_whsec(linha: str) -> Optional[str]:
    """Pega o segredo whsec_ da linha 'Ready! Your webhook signing secret is ...'."""
    achado = _WHSEC.search(linha)
    return achado.group(0) if achado else None


def gravar_variavel(caminho, nome: str, valor: str) -> None:
    """Grava NOME=valor no .env. Troca as linhas ativas com esse nome, sem mexer nos comentários."""
    caminho = Path(caminho)
    texto = ""
    if caminho.exists():
        bruto = caminho.read_bytes()
        try:
            texto = bruto.decode("utf-8-sig")
        except UnicodeDecodeError:
            texto = bruto.decode("cp1252")
    linhas = texto.splitlines()
    padrao = re.compile(rf"^\s*{re.escape(nome)}\s*=")
    nova = f"{nome}={valor}"
    encontrou = False
    for indice, linha in enumerate(linhas):
        if padrao.match(linha):
            linhas[indice] = nova
            encontrou = True
    if not encontrou:
        linhas.append(nova)
    caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def site_esta_no_ar(porta: int = 5000) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", porta), timeout=1):
            return True
    except OSError:
        return False
