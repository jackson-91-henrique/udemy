# Alugue Sua Casa

Site de aluguel de casas feito em **Flask** (Python). Visitantes veem e buscam casas. Quem tem conta anuncia, edita, marca como alugada e remove anúncios.

## Recursos

- **Visitante** (sem login): página inicial, busca por bairro ou por valor, filtros, ordenação, paginação, detalhe com galeria, contato por ligação, WhatsApp e mapa.
- **Cadastro, login e logout** com senha protegida (hash) e proteção CSRF.
- **Anunciar casa**: nome do lugar, localização ou os dois, bairro, tipo, valor, telefone, quartos, banheiros, vagas, área, descrição, e respostas sim/não sobre garagem, água separada, luz separada, portão, mobiliada e pets. Lote independente ou dividido.
- **Fotos**: envio de até 10 por casa, remoção individual, escolha de capa, remoção automática das fotos do disco.
- **Situação do anúncio**: "Casa para alugar" ou "Casa alugada", alternável com um clique.
- **Remover anúncio** com confirmação.
- **Favoritos** para quem tem conta.
- **Perfil** com foto opcional (aparece como avatar ao lado dos anúncios; sem foto, mostra as iniciais).
- **API JSON** somente leitura, com autocompletar de bairros.
- **Tema claro e escuro**, layout responsivo e menu mobile.

## Como rodar (resumo)

Passo a passo completo com comandos para copiar: [docs/COMANDOS_POWERSHELL.md](docs/COMANDOS_POWERSHELL.md).

```powershell
cd C:\dev\codigo\udemy\day-83\site_casas_aluguel
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python gerenciar_usuarios.py criar --email SEU_EMAIL --nome "SEU NOME" --senha SUA_SENHA
python seed.py --email SEU_EMAIL
python run.py
```

Depois abra http://127.0.0.1:5000 e entre com o e-mail e a senha que você cadastrou.
O projeto não tem nenhum login fixo: as contas são criadas pelo terminal (veja `docs/COMANDOS_POWERSHELL.md`).

## Testes

```powershell
python -m pytest
```

## Estrutura

```
app/        núcleo (config, modelos, formulários, regras de negócio)
web/        páginas HTML (main, auth, painel)
api/        API JSON
template/   templates Jinja2
static/     css, js, img, fotos, favicon
instance/   banco SQLite local
tests/      testes automatizados
docs/       documentação (arquitetura, design, API, comandos)
run.py      inicia o site
seed.py     cria casas de exemplo para uma conta existente
gerenciar_usuarios.py  criar, listar, trocar senha e remover contas pelo terminal
```

Detalhes em [docs/ARQUITETURA.md](docs/ARQUITETURA.md).

## Design

As escolhas visuais seguem as lições do Dia 65 (teoria das cores, tipografia, hierarquia, layout, alinhamento, espaço em branco, UX e combate a dark patterns). Veja [docs/DESIGN.md](docs/DESIGN.md).
