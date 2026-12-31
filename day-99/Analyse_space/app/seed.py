"""Carga inicial: modelos do catálogo e lançamentos do CSV.

Só grava quando as tabelas estão vazias. Para recarregar, apague instance/analyse_space.db.
"""

from app.catalogo import MODELOS, modelo_do_foguete
from app.espaco import ler_csv
from app.extensions import db
from app.models import Lancamento, Modelo


def garantir_dados_iniciais(caminho_csv):
    if Modelo.query.first() is None:
        for dados in MODELOS:
            db.session.add(Modelo(
                slug=dados["slug"],
                nome=dados["nome"],
                fabricante=dados["fabricante"],
                pais=dados["pais"],
                status=dados["status"],
                prefixos="|".join(dados["prefixos"]),
                altura_m=dados["altura_m"],
                diametro_m=dados["diametro_m"],
                massa_kg=dados["massa_kg"],
                empuxo_kn=dados["empuxo_kn"],
                carga_util_leo_kg=dados["carga_util_leo_kg"],
                estagios=dados["estagios"],
                cor=dados["cor"],
                descricao=dados["descricao"],
                imagem=f"foguetes/{dados['slug']}.svg",
            ))
        db.session.commit()

    if Lancamento.query.first() is None:
        modelos = {modelo.slug: modelo for modelo in Modelo.query.all()}
        for registro in ler_csv(caminho_csv):
            data = registro["data"]
            slug = modelo_do_foguete(registro["foguete"])
            db.session.add(Lancamento(
                data=data,
                ano=data.year,
                mes=data.month,
                organizacao=registro["organizacao"],
                pais=registro["pais"],
                local=registro["local"],
                foguete=registro["foguete"],
                missao=registro["missao"],
                status_missao=registro["status_missao"],
                status_foguete=registro["status_foguete"],
                preco_milhoes=registro["preco"],
                fonte=registro["fonte"],
                modelo=modelos.get(slug),
            ))
        db.session.commit()
