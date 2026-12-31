import sqlite3
from datetime import datetime

import numpy as np
from PIL import Image

LADO_ANALISE = 300      # a imagem é reduzida para este tamanho antes da análise
TAMANHO_BLOCO = 16      # tons vizinhos dentro de 16 níveis por canal formam um grupo
MINIMO_PIXELS = 5       # grupo com menos pixels que isso é ruído de compressão
FRACAO_MINIMA = 0.0002  # ou grupo que cobre menos de 0,02% da imagem


def _abrir_rgb(caminho):
    imagem = Image.open(caminho)
    if imagem.mode in ("RGBA", "LA", "P"):
        # Transparência vira fundo branco, em vez de preto
        imagem = Image.alpha_composite(
            Image.new("RGBA", imagem.size, (255, 255, 255, 255)),
            imagem.convert("RGBA"),
        )
    return imagem.convert("RGB")


def extrair_cores(caminho, tolerancia=30, maximo=200):
    """Retorna as cores distintas da imagem, da mais para a menos frequente.

    Tons vizinhos são agrupados antes de contar, para que degradês não sumam.
    `tolerancia` é a diferença mínima (escala RGB de 0 a 441) entre duas cores da lista.
    """
    imagem = _abrir_rgb(caminho)
    imagem.thumbnail((LADO_ANALISE, LADO_ANALISE))
    pixels = np.asarray(imagem, dtype=np.int64).reshape(-1, 3)

    niveis = 256 // TAMANHO_BLOCO
    blocos = pixels // TAMANHO_BLOCO
    chaves = (blocos[:, 0] * niveis + blocos[:, 1]) * niveis + blocos[:, 2]
    _, grupos, contagens = np.unique(chaves, return_inverse=True, return_counts=True)

    # Cor média real dos pixels de cada grupo
    somas = np.zeros((len(contagens), 3))
    np.add.at(somas, grupos, pixels)
    medias = somas / contagens[:, None]

    minimo = max(MINIMO_PIXELS, int(len(pixels) * FRACAO_MINIMA))
    escolhidas = []
    for i in np.argsort(-contagens):
        if contagens[i] < minimo or len(escolhidas) >= maximo:
            break
        cor = medias[i]
        if not escolhidas or np.min(np.linalg.norm(np.array(escolhidas) - cor, axis=1)) >= tolerancia:
            escolhidas.append(cor)

    return ["#%02x%02x%02x" % tuple(int(round(c)) for c in cor) for cor in escolhidas]


def formatar_paleta(linha):
    return {
        "id": linha["id"],
        "nome": linha["nome"],
        "origem": linha["origem"],
        "cores": linha["cores"].split(","),
    }


def salvar_paleta(db, cores, usuario_id=None):
    """Salva o conjunto só se ele ainda não existir. Retorna (id, nova)."""
    texto = ",".join(cores)
    existente = db.execute("SELECT id FROM paletas WHERE cores = ?", (texto,)).fetchone()
    if existente:
        return existente["id"], False
    nome = "Extraída da foto " + datetime.now().strftime("%d/%m %H:%M")
    cursor = db.execute(
        "INSERT INTO paletas (nome, cores, origem, usuario_id) VALUES (?, ?, 'extraida', ?)",
        (nome, texto, usuario_id),
    )
    db.commit()
    return cursor.lastrowid, True


def listar_paletas(db):
    linhas = db.execute(
        "SELECT id, nome, cores, origem FROM paletas "
        "ORDER BY CASE origem WHEN 'pronta' THEN 0 ELSE 1 END, id"
    ).fetchall()
    return [formatar_paleta(l) for l in linhas]


def _paleta_salva(db, paleta_id):
    """Busca uma paleta que o usuário salvou. Paletas prontas não aparecem aqui."""
    return db.execute(
        "SELECT id, nome, cores, origem FROM paletas WHERE id = ? AND origem != 'pronta'",
        (paleta_id,),
    ).fetchone()


def remover_cores_da_paleta(db, paleta_id, cores):
    """Tira cores de uma paleta salva. Retorna (situacao, paleta).

    situacao: 'alterada', 'apagada' (ficou sem cores), 'nao_encontrada' ou 'duplicada'.
    """
    linha = _paleta_salva(db, paleta_id)
    if linha is None:
        return "nao_encontrada", None
    restantes = [c for c in linha["cores"].split(",") if c not in cores]
    if not restantes:
        db.execute("DELETE FROM paletas WHERE id = ?", (paleta_id,))
        db.commit()
        return "apagada", None
    try:
        db.execute("UPDATE paletas SET cores = ? WHERE id = ?", (",".join(restantes), paleta_id))
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        return "duplicada", None
    return "alterada", formatar_paleta(_paleta_salva(db, paleta_id))


def apagar_paletas(db, ids):
    """Apaga conjuntos salvos pelos ids. Paletas prontas são ignoradas. Retorna os ids apagados."""
    marcas = ",".join("?" * len(ids))
    existentes = [
        l["id"] for l in db.execute(
            f"SELECT id FROM paletas WHERE origem != 'pronta' AND id IN ({marcas})", ids
        )
    ]
    if existentes:
        marcas_ok = ",".join("?" * len(existentes))
        db.execute(f"DELETE FROM paletas WHERE id IN ({marcas_ok})", existentes)
        db.commit()
    return existentes


def salvar_cores(db, cores, usuario_id=None):
    """Salva cada cor escolhida. Retorna (novas, ja_salvas)."""
    novas, ja_salvas = [], []
    for hex_cor in cores:
        cursor = db.execute(
            "INSERT OR IGNORE INTO cores_salvas (hex, usuario_id) VALUES (?, ?)",
            (hex_cor, usuario_id),
        )
        (novas if cursor.rowcount == 1 else ja_salvas).append(hex_cor)
    db.commit()
    return novas, ja_salvas


def apagar_cores_salvas(db, cores):
    """Apaga cores da lista de cores salvas. Retorna as que existiam e foram apagadas."""
    marcas = ",".join("?" * len(cores))
    existentes = [
        l["hex"] for l in db.execute(f"SELECT hex FROM cores_salvas WHERE hex IN ({marcas})", cores)
    ]
    db.execute(f"DELETE FROM cores_salvas WHERE hex IN ({marcas})", cores)
    db.commit()
    return existentes


def listar_cores(db):
    return [l["hex"] for l in db.execute("SELECT hex FROM cores_salvas ORDER BY id").fetchall()]


def cores_ja_salvas(db):
    return set(listar_cores(db))
