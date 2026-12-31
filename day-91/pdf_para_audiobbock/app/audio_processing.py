"""Operações de áudio: junção das partes MP3 e ajustes de velocidade e volume com ffmpeg."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Iterable


class AudioProcessingError(RuntimeError):
    """Falha ao processar o arquivo de áudio."""


def find_ffmpeg(configured: str = "ffmpeg") -> str | None:
    """Localiza o ffmpeg e devolve o caminho completo, ou None se não encontrar.

    Ordem de busca:
    1. o caminho definido em FFMPEG_PATH, se for um arquivo existente;
    2. o PATH do sistema;
    3. no Windows, os aliases e os pacotes instalados pelo winget.

    A etapa 3 existe porque o PATH só é lido quando um programa abre. Um terminal
    aberto antes da instalação (por exemplo, o terminal do PyCharm) não enxerga o
    ffmpeg recém-instalado, mesmo que ele esteja instalado corretamente.
    """
    configured_path = Path(configured)
    if configured_path.is_file():
        return str(configured_path)

    found = shutil.which(configured)
    if found:
        return found

    for candidate in _winget_candidates():
        if candidate.is_file():
            return str(candidate)
    return None


def _winget_candidates() -> list[Path]:
    local_appdata = os.environ.get("LOCALAPPDATA")
    if not local_appdata:
        return []
    winget = Path(local_appdata) / "Microsoft" / "WinGet"
    candidates = [winget / "Links" / "ffmpeg.exe"]
    packages = winget / "Packages"
    if packages.is_dir():
        candidates.extend(sorted(packages.glob("Gyan.FFmpeg*/**/bin/ffmpeg.exe")))
    return candidates


def concat_mp3(parts: Iterable[Path], destination) -> Path:
    """Junta os blocos MP3 em sequência. Quadros MP3 podem ser concatenados byte a byte."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as output:
        for part in parts:
            output.write(Path(part).read_bytes())
    return destination


def apply_speed_and_volume(source, destination, speed: float, volume_factor: float,
                           ffmpeg_bin: str = "ffmpeg") -> Path:
    """Ajusta a velocidade (sem alterar o tom) e o volume. Sem ajustes, apenas copia o arquivo."""
    source, destination = Path(source), Path(destination)
    filters = []
    if abs(speed - 1.0) > 0.001:
        filters.append(f"atempo={speed:.2f}")
    if abs(volume_factor - 1.0) > 0.001:
        filters.append(f"volume={volume_factor:.2f}")
    if not filters:
        shutil.copyfile(source, destination)
        return destination

    command = [
        ffmpeg_bin, "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(source),
        "-filter:a", ",".join(filters),
        "-codec:a", "libmp3lame", "-b:a", "128k",
        str(destination),
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=False, timeout=900)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise AudioProcessingError(f"Não foi possível executar o ffmpeg: {exc}") from exc
    if result.returncode != 0:
        raise AudioProcessingError(f"O ffmpeg falhou: {result.stderr.strip()[:300]}")
    return destination
