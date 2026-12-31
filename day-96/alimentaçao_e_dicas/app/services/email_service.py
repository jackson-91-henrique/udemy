"""Envio de e-mails pelo servidor SMTP definido no arquivo .env.

Usa só a biblioteca padrão do Python (smtplib e email), sem dependências extras.
"""
import smtplib
import ssl
from email.message import EmailMessage
from html import escape as escapar_html

from app.services.saude import AVISO_SAUDE, PORCAO_PADRAO, resumo_carboidratos, tabela_para_diabetes, texto_porcao
from app.utils import atribuicao_para, rotulo_codigo


class EmailError(Exception):
    """Não foi possível enviar o e-mail. A mensagem já diz o que conferir."""


class EmailNaoConfigurado(EmailError):
    """O servidor de e-mail ainda não foi configurado no .env."""


def enviar_email(destinatario, assunto, texto, html, config, anexos=()):
    """Envia a mensagem com versão em texto, versão HTML e anexos.

    `anexos` é uma sequência de tuplas: (nome_do_arquivo, bytes_do_arquivo).
    """
    servidor = config.get("MAIL_SERVER")
    remetente = config.get("MAIL_DEFAULT_SENDER")
    if not servidor or not remetente:
        raise EmailNaoConfigurado(
            "O envio de e-mail ainda não foi configurado. "
            "Preencha MAIL_SERVER e MAIL_DEFAULT_SENDER no arquivo .env."
        )

    porta = int(config.get("MAIL_PORT") or 587)
    mensagem = EmailMessage()
    mensagem["Subject"] = assunto
    mensagem["From"] = remetente
    mensagem["To"] = destinatario
    mensagem.set_content(texto)
    mensagem.add_alternative(html, subtype="html")
    for nome_arquivo, conteudo in anexos:
        mensagem.add_attachment(conteudo, maintype="application", subtype="pdf", filename=nome_arquivo)

    try:
        with smtplib.SMTP(servidor, porta, timeout=15) as smtp:
            if config.get("MAIL_USE_TLS"):
                smtp.starttls(context=ssl.create_default_context())
            usuario = config.get("MAIL_USERNAME")
            if usuario:
                smtp.login(usuario, config.get("MAIL_PASSWORD") or "")
            smtp.send_message(mensagem)
    except smtplib.SMTPAuthenticationError as erro:
        # Antes do OSError: a senha recusada é um problema diferente da conexão
        raise EmailError(
            "O servidor de e-mail recusou o usuário ou a senha. Confira MAIL_USERNAME e MAIL_PASSWORD "
            "no arquivo .env. No Gmail, use uma senha de app, sem espaços."
        ) from erro
    except OSError as erro:
        # Inclui falhas de DNS (servidor não encontrado), recusa de conexão e tempo esgotado
        raise EmailError(
            f"Não foi possível conectar ao servidor de e-mail ({servidor}:{porta}). "
            "Confira MAIL_SERVER, MAIL_PORT e sua conexão com a internet."
        ) from erro
    except smtplib.SMTPException as erro:
        raise EmailError(
            "Não foi possível enviar o e-mail. Confira as configurações do servidor no arquivo .env."
        ) from erro


def montar_corpo_email(produto, porcao=PORCAO_PADRAO):
    """Monta o texto simples e o HTML da mensagem, com a parte para diabetes na porção escolhida."""
    codigo = rotulo_codigo(produto)
    linhas_saude = tabela_para_diabetes(produto, porcao)
    carbo = resumo_carboidratos(produto, porcao)

    linhas = [f"Informações nutricionais: {produto['nome']}", ""]
    if produto["marcas"]:
        linhas.append(f"Marca: {produto['marcas']}")
    if produto["quantidade"]:
        linhas.append(f"Quantidade: {produto['quantidade']}")
    linhas.append(f"{codigo}: {produto['codigo']}")
    linhas += ["", "Valores por 100 g:"]
    linhas += [f"- {item['rotulo']}: {item['texto']}" for item in produto["nutrientes"]]

    linhas += ["", f"Para quem tem diabetes (porção de {texto_porcao(porcao)}):"]
    for linha in linhas_saude:
        classificacao = f" ({linha['classificacao']})" if linha["classificacao"] else ""
        linhas.append(f"- {linha['rotulo']}: {linha['na_porcao']} na porção, {linha['por_100']} por 100 g{classificacao}")
    if carbo:
        linhas.append(
            f"Carboidratos nesta porção: {carbo['na_porcao']}, cerca de {carbo['porcoes']} "
            f"porções de carboidrato (1 porção = {carbo['por_porcao']} g)."
        )
    linhas.append(AVISO_SAUDE)

    linhas += ["", "Ingredientes:", produto["ingredientes"] or "Não informados."]
    linhas += ["", "Um PDF com estas informações está em anexo.", "", atribuicao_para(produto)]
    texto = "\n".join(linhas)

    cabecalho = []
    if produto["marcas"]:
        cabecalho.append(f'<p style="margin:0 0 4px;">Marca: {escapar_html(produto["marcas"])}</p>')
    cabecalho.append(f'<p style="margin:0 0 16px;">{escapar_html(codigo)}: {escapar_html(produto["codigo"])}</p>')

    celulas = "".join(
        f'<tr><td style="padding:8px;border-bottom:1px solid #e5e7eb;">{escapar_html(item["rotulo"])}</td>'
        f'<td style="padding:8px;border-bottom:1px solid #e5e7eb;text-align:right;font-weight:bold;">'
        f'{escapar_html(item["texto"])}</td></tr>'
        for item in produto["nutrientes"]
    )
    celulas_saude = "".join(
        f'<tr><td style="padding:8px;border-bottom:1px solid #e5e7eb;">{escapar_html(linha["rotulo"])}</td>'
        f'<td style="padding:8px;border-bottom:1px solid #e5e7eb;text-align:right;">{escapar_html(linha["por_100"])}</td>'
        f'<td style="padding:8px;border-bottom:1px solid #e5e7eb;text-align:right;font-weight:bold;">'
        f'{escapar_html(linha["na_porcao"])}</td>'
        f'<td style="padding:8px;border-bottom:1px solid #e5e7eb;">{escapar_html(linha["classificacao"] or "—")}</td></tr>'
        for linha in linhas_saude
    )
    bloco_carbo = (
        f'<p style="font-size:14px;line-height:1.5;">Carboidratos nesta porção: <strong>{escapar_html(carbo["na_porcao"])}</strong>, '
        f'cerca de {escapar_html(carbo["porcoes"])} porções de carboidrato (1 porção = {carbo["por_porcao"]} g).</p>'
        if carbo else ""
    )
    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<body style="margin:0;padding:24px;background:#f8faf7;font-family:Arial,Helvetica,sans-serif;color:#1f2937;">
  <div style="max-width:620px;margin:0 auto;background:#ffffff;border:1px solid #e5e7eb;border-radius:16px;padding:24px;">
    <p style="margin:0;color:#15803d;font-weight:bold;">Alimentação e dicas</p>
    <h1 style="color:#14532d;font-size:22px;margin:8px 0 16px;">{escapar_html(produto["nome"])}</h1>
    {"".join(cabecalho)}
    <h2 style="color:#14532d;font-size:17px;margin:16px 0 8px;">Valores por 100 g</h2>
    <table style="width:100%;border-collapse:collapse;font-size:14px;">{celulas}</table>
    <h2 style="color:#14532d;font-size:17px;margin:20px 0 8px;">Para quem tem diabetes (porção de {escapar_html(texto_porcao(porcao))})</h2>
    <table style="width:100%;border-collapse:collapse;font-size:14px;">
      <tr style="color:#14532d;"><th style="padding:8px;text-align:left;">Nutriente</th><th style="padding:8px;text-align:right;">Por 100 g</th><th style="padding:8px;text-align:right;">Na porção</th><th style="padding:8px;text-align:left;">Classificação</th></tr>
      {celulas_saude}
    </table>
    {bloco_carbo}
    <p style="font-size:12px;color:#6b7280;">{escapar_html(AVISO_SAUDE)}</p>
    <h2 style="color:#14532d;font-size:17px;margin:20px 0 8px;">Ingredientes</h2>
    <p style="font-size:14px;line-height:1.5;">{escapar_html(produto["ingredientes"] or "Não informados.")}</p>
    <p style="font-size:12px;color:#6b7280;margin-top:24px;">Um PDF com estas informações está em anexo.<br>{escapar_html(atribuicao_para(produto))}</p>
  </div>
</body>
</html>
"""
    return texto, html
