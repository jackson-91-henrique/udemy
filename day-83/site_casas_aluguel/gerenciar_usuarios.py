"""Gerencia as contas de usuário e as casas pelo terminal, sem precisar do site.

Rode dentro da pasta do projeto, com o venv ativo:

    python gerenciar_usuarios.py listar
    python gerenciar_usuarios.py criar --email E --nome "Nome" [--senha S]
    python gerenciar_usuarios.py senha --email E [--senha S]
    python gerenciar_usuarios.py listar-casas --email E
    python gerenciar_usuarios.py apagar-casas --email E --ids 7 8 9
    python gerenciar_usuarios.py remover --email E --transferir-casas-para OUTRO_E
    python gerenciar_usuarios.py remover --email E --apagar-casas
    python gerenciar_usuarios.py remover --email E

Regra de segurança: remover uma conta que tem casas exige escolher o que fazer
com elas. Nada é apagado por engano. Sem --senha, o programa pede a senha
escondida (ela não fica no histórico do terminal).
"""
import argparse
import getpass
import sys

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import func, select, update

from app import create_app
from app.extensions import db
from app.models import STATUS, Casa, Usuario
from app.services import apagar_foto
from app.utils import formatar_moeda

SENHA_MINIMA = 6


class ErroUsuario(Exception):
    """Erro com mensagem pronta para mostrar no terminal."""


# ---------- contas ----------

def normalizar_email(texto):
    try:
        validate_email(texto.strip(), check_deliverability=False)
    except EmailNotValidError as erro:
        raise ErroUsuario(f"E-mail inválido: {erro}") from erro
    return texto.strip().lower()


def buscar_usuario(email):
    return db.session.scalar(select(Usuario).where(Usuario.email == normalizar_email(email)))


def _exigir_usuario(email):
    usuario = buscar_usuario(email)
    if usuario is None:
        raise ErroUsuario(f"Não existe nenhuma conta com o e-mail {email.strip().lower()}.")
    return usuario


def _validar_senha(senha):
    if not senha or len(senha) < SENHA_MINIMA:
        raise ErroUsuario(f"A senha precisa ter pelo menos {SENHA_MINIMA} caracteres.")


def criar_usuario(email, nome, senha):
    email = normalizar_email(email)
    if not nome or not nome.strip():
        raise ErroUsuario("Informe o nome do usuário.")
    _validar_senha(senha)
    if buscar_usuario(email) is not None:
        raise ErroUsuario(f"Já existe uma conta com o e-mail {email}.")

    usuario = Usuario(nome=nome.strip(), email=email)
    usuario.definir_senha(senha)
    db.session.add(usuario)
    db.session.commit()
    return usuario


def trocar_senha(email, senha):
    usuario = _exigir_usuario(email)
    _validar_senha(senha)
    usuario.definir_senha(senha)
    db.session.commit()
    return usuario


def listar_usuarios():
    return db.session.scalars(select(Usuario).order_by(Usuario.id)).all()


# ---------- casas ----------

def contar_casas(usuario_id):
    return db.session.scalar(select(func.count(Casa.id)).where(Casa.proprietario_id == usuario_id))


def listar_casas(email):
    usuario = _exigir_usuario(email)
    return db.session.scalars(
        select(Casa).where(Casa.proprietario_id == usuario.id).order_by(Casa.id)
    ).all()


def conferir_apagar_casas(email, ids):
    """Valida os ids sem apagar nada. Retorna as casas que seriam apagadas."""
    usuario = _exigir_usuario(email)
    ids = sorted(set(ids))
    if not ids:
        raise ErroUsuario("Informe pelo menos um id de casa (veja com listar-casas).")

    casas = db.session.scalars(select(Casa).where(Casa.id.in_(ids))).all()
    encontrados = {c.id for c in casas}
    nao_encontrados = [i for i in ids if i not in encontrados]
    if nao_encontrados:
        raise ErroUsuario(f"Casa(s) não encontrada(s): {nao_encontrados}. Nada foi apagado.")

    alheias = [c.id for c in casas if c.proprietario_id != usuario.id]
    if alheias:
        raise ErroUsuario(
            f"Estas casas não são da conta {usuario.email}: {alheias}. Nada foi apagado."
        )
    return casas


def apagar_casas(email, ids):
    """Apaga casas específicas da conta, junto com as fotos. Retorna quantas apagou."""
    casas = conferir_apagar_casas(email, ids)
    arquivos = [foto.arquivo for casa in casas for foto in casa.fotos]
    for casa in casas:
        db.session.delete(casa)
    db.session.commit()
    for arquivo in arquivos:
        apagar_foto(arquivo)
    return len(casas)


# ---------- remoção de conta ----------

def conferir_remocao(email, transferir_para=None, apagar_casas_junto=False):
    """Valida a remoção sem alterar nada. Retorna (usuario, total_de_casas)."""
    if transferir_para and apagar_casas_junto:
        raise ErroUsuario("Escolha só uma opção: --transferir-casas-para ou --apagar-casas.")

    usuario = _exigir_usuario(email)
    total = contar_casas(usuario.id)

    if total and not transferir_para and not apagar_casas_junto:
        raise ErroUsuario(
            f"A conta {usuario.email} tem {total} casa(s). Nada foi apagado.\n"
            "Escolha uma opção:\n"
            "  --transferir-casas-para OUTRO_EMAIL   passa as casas para outra conta (recomendado)\n"
            "  --apagar-casas                         apaga as casas e as fotos junto"
        )

    if transferir_para:
        destino = _exigir_usuario(transferir_para)
        if destino.id == usuario.id:
            raise ErroUsuario("A conta de destino não pode ser a mesma que você está removendo.")
    return usuario, total


def remover_usuario(email, transferir_para=None, apagar_casas_junto=False):
    """Remove a conta. Retorna quantas casas foram transferidas ou apagadas."""
    usuario, total = conferir_remocao(email, transferir_para, apagar_casas_junto)

    foto_perfil = usuario.foto_perfil
    arquivos = []
    if apagar_casas_junto:
        arquivos = [foto.arquivo for casa in usuario.casas for foto in casa.fotos]

    if transferir_para:
        destino = _exigir_usuario(transferir_para)
        # Troca o dono das casas. As fotos ficam nas casas, então nenhuma foto é apagada.
        db.session.execute(
            update(Casa).where(Casa.proprietario_id == usuario.id).values(proprietario_id=destino.id)
        )
        db.session.commit()

    if foto_perfil:
        arquivos.append(foto_perfil)

    db.session.delete(usuario)
    db.session.commit()

    # Só apaga arquivos depois que o banco confirmou a alteração
    for arquivo in arquivos:
        apagar_foto(arquivo)
    return total


# ---------- terminal ----------

def _confirmado(pergunta):
    return input(pergunta).strip().upper() == "SIM"


def _ler_senha(senha_informada):
    if senha_informada:
        return senha_informada
    senha = getpass.getpass("Digite a senha (não aparece na tela): ")
    confirmacao = getpass.getpass("Repita a senha: ")
    if senha != confirmacao:
        raise ErroUsuario("As senhas não coincidem.")
    return senha


def _montar_parser():
    parser = argparse.ArgumentParser(description="Gerencia as contas e casas do Alugue Sua Casa.")
    comandos = parser.add_subparsers(dest="comando", required=True)

    comandos.add_parser("listar", help="mostra todas as contas cadastradas")

    criar = comandos.add_parser("criar", help="cria uma nova conta")
    criar.add_argument("--email", required=True)
    criar.add_argument("--nome", required=True)
    criar.add_argument("--senha", help="se omitir, o programa pede a senha escondida")

    senha = comandos.add_parser("senha", help="troca a senha de uma conta existente")
    senha.add_argument("--email", required=True)
    senha.add_argument("--senha", help="se omitir, o programa pede a senha escondida")

    listar_c = comandos.add_parser("listar-casas", help="mostra as casas de uma conta, com o id de cada uma")
    listar_c.add_argument("--email", required=True)

    apagar_c = comandos.add_parser("apagar-casas", help="apaga casas específicas (pelo id) de uma conta")
    apagar_c.add_argument("--email", required=True)
    apagar_c.add_argument("--ids", nargs="+", type=int, required=True, help="ids das casas, separados por espaço")
    apagar_c.add_argument("--sim", action="store_true", help="não pede confirmação")

    remover = comandos.add_parser("remover", help="remove a conta (com as casas: transfira ou apague)")
    remover.add_argument("--email", required=True)
    grupo = remover.add_mutually_exclusive_group()
    grupo.add_argument("--transferir-casas-para", metavar="OUTRO_EMAIL",
                       help="passa as casas desta conta para outra (nada é apagado)")
    grupo.add_argument("--apagar-casas", action="store_true", help="apaga as casas e as fotos junto")
    remover.add_argument("--sim", action="store_true", help="não pede confirmação")
    return parser


def main(argv=None):
    args = _montar_parser().parse_args(argv)
    app = create_app()

    with app.app_context():
        try:
            if args.comando == "listar":
                usuarios = listar_usuarios()
                if not usuarios:
                    print("Nenhum usuário cadastrado ainda.")
                for u in usuarios:
                    print(f"{u.id:>3}  {u.email:<32} {u.nome:<24} casas: {len(u.casas)}")

            elif args.comando == "criar":
                usuario = criar_usuario(args.email, args.nome, _ler_senha(args.senha))
                print(f"Conta criada: {usuario.email} (id {usuario.id}). Já pode entrar no site.")

            elif args.comando == "senha":
                usuario = trocar_senha(args.email, _ler_senha(args.senha))
                print(f"Senha alterada para {usuario.email}.")

            elif args.comando == "listar-casas":
                casas = listar_casas(args.email)
                if not casas:
                    print("Esta conta não tem casas.")
                for c in casas:
                    bairro = c.bairro or "-"
                    print(f"{c.id:>4}  {c.titulo:<28} {bairro:<20} {formatar_moeda(c.valor_aluguel):>10}  {STATUS[c.status]}")

            elif args.comando == "apagar-casas":
                casas = conferir_apagar_casas(args.email, args.ids)
                ids_texto = ", ".join(str(c.id) for c in casas)
                pergunta = f"Vai apagar {len(casas)} casa(s) (ids {ids_texto}) com as fotos. Digite SIM: "
                if not args.sim and not _confirmado(pergunta):
                    print("Cancelado. Nada foi apagado.")
                    return 0
                apagadas = apagar_casas(args.email, args.ids)
                print(f"{apagadas} casa(s) apagada(s).")

            elif args.comando == "remover":
                usuario, total = conferir_remocao(args.email, args.transferir_casas_para, args.apagar_casas)
                email_conta = usuario.email
                destino = args.transferir_casas_para.strip().lower() if args.transferir_casas_para else None

                if destino:
                    pergunta = (f"Vai apagar a conta {email_conta} e passar {total} casa(s) para {destino}. "
                                "Nenhuma casa será apagada. Digite SIM: ")
                elif args.apagar_casas:
                    pergunta = f"Vai apagar a conta {email_conta} e {total} casa(s), com as fotos. Digite SIM: "
                else:
                    pergunta = f"Vai apagar a conta {email_conta}. Digite SIM: "

                if not args.sim and not _confirmado(pergunta):
                    print("Cancelado. Nada foi apagado.")
                    return 0

                total = remover_usuario(args.email, args.transferir_casas_para, args.apagar_casas)
                if destino:
                    print(f"Conta removida. {total} casa(s) passaram para {destino}.")
                elif args.apagar_casas:
                    print(f"Conta removida. {total} casa(s) apagadas junto.")
                else:
                    print("Conta removida.")

        except ErroUsuario as erro:
            print(f"ERRO: {erro}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
