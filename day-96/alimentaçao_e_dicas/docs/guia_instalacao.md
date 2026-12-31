# Alimentação e dicas — guia de instalação e uso

Site em Flask que pesquisa alimentos em duas bases públicas e gratuitas:

- **USDA FoodData Central**: alimentos in natura (frutas, legumes, grãos, ovos...), que aparecem primeiro na busca.
- **Open Food Facts**: produtos industrializados, filtrados pelo Brasil e ordenados pela popularidade.

O visitante vê a tabela nutricional por 100 g, baixa um PDF ou recebe tudo por e-mail.

---

## 1. Estrutura de pastas

```
alimentaçao_E_dicas/
├── app/                    # código da aplicação
│   ├── __init__.py         # fábrica create_app() (monta o Flask)
│   ├── config.py           # configurações (lê o arquivo .env)
│   ├── utils.py            # funções auxiliares (formatação, validação, nome de arquivo, atribuição)
│   ├── alimentos_naturais.py  # lista de frutas, legumes e outros alimentos in natura (nome em português)
│   ├── fotos.py            # fotos: arquivo próprio, Wikimedia Commons ou ilustração de reserva
│   ├── api/                # integração com as APIs externas
│   │   ├── base.py         # base comum: requisições, cache e erros
│   │   ├── openfoodfacts.py  # produtos industrializados
│   │   └── usda.py         # alimentos in natura (USDA FoodData Central)
│   ├── web/                # rotas do site
│   │   └── routes.py
│   └── services/           # PDF (ReportLab) e e-mail (SMTP)
│       ├── pdf_service.py
│       ├── email_service.py
│       └── saude.py        # porção, carboidratos e classificação para quem tem diabetes
├── templates/              # páginas HTML (Jinja2) — o Flask exige o nome "templates"
├── static/                 # arquivos públicos
│   ├── css/                # estilos
│   ├── js/                 # JavaScript
│   ├── img/                # ilustrações e imagens do site
│   ├── fotos/              # fotos próprias (opcional)
│   └── favicon/            # ícone da aba do navegador
├── instance/               # configurações locais opcionais (não vai para o GitHub)
├── tests/                  # testes automatizados (pytest)
├── docs/                   # esta documentação
├── venv/                   # ambiente virtual — criado pelos comandos (não vem no zip)
├── run.py                  # ponto de entrada: inicia o servidor
├── requirements.txt        # dependências de execução
├── requirements-dev.txt    # dependências de execução + pytest
├── pytest.ini              # configuração dos testes
├── .env.example            # modelo de configuração
└── .gitignore
```

---

## 2. Comandos no PowerShell (copie e cole na ordem)

> **Use sempre a pasta nova `alimentaçao_E_dicas`**, criada pelo passo 2. Não rode os comandos dentro de outra pasta do curso (por exemplo `Analyse_police`): ela tem outro projeto, com outras dependências, e os arquivos deste projeto não estão lá.

Os comandos partem do zip `alimentaçao_E_dicas.zip` na pasta **Downloads**. Se o zip estiver em outro lugar, troque o caminho no passo 2.

```powershell
# 1) Vá para a pasta day-96, onde o projeto deve ficar
cd C:\dev\codigo\udemy\day-96

# 2) Extraia o zip. Ele cria a pasta NOVA alimentaçao_E_dicas dentro de day-96
Expand-Archive -Path "$HOME\Downloads\alimentaçao_E_dicas.zip" -DestinationPath "C:\dev\codigo\udemy\day-96" -Force

# 3) Entre na pasta do projeto
cd "C:\dev\codigo\udemy\day-96\alimentaçao_E_dicas"

# 4) Confira se está na pasta certa. O resultado tem que ser True
Test-Path .\requirements-dev.txt

# 5) Libera a execução de scripts só nesta janela.
#    Se aparecer aviso de "substituída por uma política em um escopo mais específico", pode ignorar.
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force

# 6) Cria o ambiente virtual dentro do projeto
py -m venv venv

# 7) Ativa o ambiente virtual. O prompt tem que começar com (venv)
.\venv\Scripts\Activate.ps1

# 8) Instala as dependências do projeto
python -m pip install -r requirements-dev.txt

# 9) Cria o arquivo de configuração a partir do modelo
Copy-Item .env.example .env

# 10) Roda os testes. O esperado é aparecer "104 passed"
python -m pytest

# 11) Inicia o site
python run.py
```

Depois, abra no navegador: **http://127.0.0.1:5000**

Para parar o servidor, volte ao PowerShell e pressione `Ctrl + C`.

**Antes de seguir para o passo seguinte, confira:**
- O passo 4 mostrou `True`.
- O passo 7 mostrou `(venv)` no início da linha.
- O passo 8 terminou sem linhas vermelhas de erro.

Se algum desses falhar, pare e veja a seção 7.

### Nas próximas vezes

```powershell
cd "C:\dev\codigo\udemy\day-96\alimentaçao_E_dicas"
.\venv\Scripts\Activate.ps1
python run.py
```

> Se o comando `py` não funcionar, use `python` no lugar dele no passo 6.

### Já tinha o projeto instalado e recebeu um zip novo?

Extraia o zip por cima da pasta antiga (o passo 2 aceita isso, por causa do `-Force`) e rode:

```powershell
cd "C:\dev\codigo\udemy\day-96\alimentaçao_E_dicas"
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pytest
```

Não há biblioteca nova nesta versão. O `pip` só confirma as que já estão instaladas.

Depois, confira o arquivo `.env` como indica a seção 4. Se ele tiver linhas `MAIL_...` sem `#`, comente-as.

---

## 3. Usando o PyCharm com este projeto

O PyCharm precisa usar o Python do **venv deste projeto**, não o Python geral do computador. Senão, ele não encontra o Flask, mesmo com a instalação feita no terminal.

1. No PyCharm, abra a pasta `C:\dev\codigo\udemy\day-96\alimentaçao_E_dicas` (**File > Open**).
2. Abra **File > Settings > Project: alimentaçao_E_dicas > Python Interpreter**.
3. Clique em **Add Interpreter > Add Local Interpreter > Existing** e escolha:
   `C:\dev\codigo\udemy\day-96\alimentaçao_E_dicas\venv\Scripts\python.exe`
4. Use o botão ▶ do `run.py` ou rode `python run.py` no terminal do PyCharm, que já abre com o venv.

---

## 4. Configurar o arquivo .env

O arquivo `.env` é criado no passo 9 a partir do `.env.example`. Ele já vem pronto para usar, **sem e-mail configurado**. Isso é de propósito: os valores de exemplo do e-mail não funcionam, e deixá-los ativos fazia o site tentar enviar com uma senha falsa.

### 4.1 Chave do USDA (recomendado)

Os alimentos in natura usam a base USDA. Sem chave própria, o site usa uma chave de demonstração, que aceita poucas consultas por hora. Para uso normal:

1. Cadastre-se gratuitamente em https://fdc.nal.usda.gov/api-key-signup
2. Copie a chave que aparece depois do cadastro (ela costuma chegar também por e-mail).
3. No `.env`, tire o `#` do início da linha e coloque a chave:

```
USDA_API_KEY=sua-chave-aqui
```

Não é obrigatório para o site abrir, mas sem ela a busca de frutas pode mostrar "Limite de consultas" depois de algumas pesquisas.

### 4.2 Envio de e-mail (opcional)

Se quiser enviar as informações por e-mail, tire o `#` das linhas `MAIL_...` e preencha:

```
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=seu-email@gmail.com
MAIL_PASSWORD=sua-senha-de-app-sem-espacos
MAIL_DEFAULT_SENDER=seu-email@gmail.com
```

- No Gmail, a senha normal não funciona. É preciso criar uma **senha de app**. Ela exige verificação em duas etapas na conta Google.
- Não deixe espaços na senha de app.
- Sem essas linhas ativas, o PDF continua funcionando e o site avisa que o e-mail ainda não foi configurado.
- Depois de mudar o `.env`, pare o servidor (`Ctrl + C`) e rode `python run.py` de novo.

> **Se você já tinha copiado o `.env` de uma versão anterior** e ele tem as linhas `MAIL_...` sem `#` com `seu-email@gmail.com`, comente todas elas (coloque `#` no início). Assim a mensagem de erro deixa de aparecer para quem não configurou o e-mail.

---

## 5. Nome do pacote x nome no código

Causa comum de erro: o nome que se instala com o pip nem sempre é o nome que se importa no código.

| Pacote (pip) | Importado no código como | Para que serve |
|---|---|---|
| `Flask` | `flask` | site e rotas |
| `requests` | `requests` | chamadas às APIs |
| `reportlab` | `reportlab` | geração do PDF |
| `python-dotenv` | `dotenv` | leitura do arquivo `.env` |
| `pytest` | `pytest` | testes |

Este projeto não usa numpy nem pandas.

---

## 6. Sobre as bases de dados

### 6.1 USDA FoodData Central (alimentos in natura)

- **Documentação:** https://fdc.nal.usda.gov/api-spec/fdc_api.html
- **Busca:** `GET /foods/search` com `query`, `dataType` (somente `Foundation` e `SR Legacy`, que são alimentos básicos, sem produtos de marca) e `api_key`.
- **Detalhe:** `GET /food/<fdcId>`, que traz a tabela nutricional.
- **Idioma:** nomes e categorias em inglês. O site mostra essa informação nas páginas.
- **Como o site escolhe o alimento:** a lista está em `app/alimentos_naturais.py`. Quando o nome pesquisado corresponde a um item (por exemplo, "limão", "banana", "aveia"), a base USDA é consultada com o nome em inglês correspondente (por exemplo, "lemon raw").
- **Licença:** domínio público. O site mostra a atribuição "USDA FoodData Central".

### 6.2 Open Food Facts (produtos industrializados)

- **Gratuita e sem chave.** Documentação: https://openfoodfacts.github.io/openfoodfacts-server/api/
- **Busca por nome:** `GET /cgi/search.pl` com `search_terms`, `json=1`, `sort_by=unique_scans_n` (produtos mais escaneados primeiro) e o filtro de país (`tagtype_0=countries`, `tag_0=brazil`).
- **Sem resultado no Brasil:** a busca é refeita no mundo todo, e a página avisa que os produtos são de outros países.
- **País:** definido por `OFF_PAIS` no `.env` (padrão `brazil`, com o nome em inglês do país).
- **Produto pelo código de barras:** `GET /api/v2/product/<codigo>.json?fields=...`
- **Limite:** a documentação indica cerca de 10 buscas por minuto. Por isso, o cliente guarda respostas em cache por 10 minutos (ajustável em `OFF_CACHE_SEGUNDOS`).
- **Licença:** ODbL. O site, o PDF e o e-mail mostram a atribuição "Open Food Facts".

---

### 6.3 Fotos dos alimentos

Cada alimento in natura tem uma foto, escolhida nesta ordem:

1. **Foto sua.** Se existir `static/fotos/<nome>.jpg` (ou `.jpeg`, `.png`, `.webp`), essa foto é usada. O nome é o identificador do alimento, sem acento e com hífen. Exemplos: `banana.jpg`, `limao-siciliano.jpg`, `grao-de-bico.jpg`. Para descobrir o nome, veja o endereço da página `/foto/...` no navegador.
2. **Wikimedia Commons.** Sem foto sua, o site busca uma foto livre na Commons. Cada foto mostra o autor e a licença na página do alimento. As fotos são guardadas em memória por 7 dias (`FOTOS_CACHE_SEGUNDOS`).
3. **Ilustração.** Se a internet falhar, aparece uma ilustração com o emoji do alimento, que não depende de rede.

Se a Commons falhar uma vez, o site espera 10 minutos antes de tentar de novo, para as páginas não ficarem lentas.

### 6.4 Parte para diabetes (tabela nutricional)

Na página de cada alimento há uma tabela com:

- **Por 100 g** e **na porção**. Digite o tamanho da porção (em gramas) e clique em **Calcular**. A tabela, o PDF e o e-mail usam essa porção.
- **Carboidratos da porção**, com a quantidade de "porções de carboidrato". Cada porção de carboidrato vale **10 g**. Essa é uma convenção de contagem; confirme com o nutricionista (ajustável em `app/services/saude.py`).
- **Classificação** de açúcar, sal (sódio) e gordura saturada, e a fibra, por 100 g. Os limites são os da rotulagem brasileira (ANVISA, RDC 429/2020), para alimentos sólidos:

| Nutriente | Baixo | Alto |
|---|---|---|
| Açúcar total | até 5 g | a partir de 15 g |
| Sal (sódio) | até 0,3 g (120 mg de sódio) | a partir de 1,5 g (600 mg de sódio) |
| Gordura saturada | até 1,5 g | a partir de 6 g |

  Para fibras: "fonte" a partir de 3 g e "rico" a partir de 6 g.

- **Limite da informação:** a base não traz índice glicêmico, então ele não aparece. O site também não calcula doses de insulina e mostra o aviso de que a orientação é da equipe de saúde.

## 7. Problemas comuns

| Mensagem | O que fazer |
|---|---|
| `Could not open requirements file: ... requirements-dev.txt` | Você está na pasta errada. Rode os passos 3 e 4 de novo. O passo 4 precisa mostrar `True`. |
| `Copy-Item ... .env.example ... não existe` | Mesma causa: pasta errada. Rode os passos 3 e 4. |
| `No module named pytest` ou `No module named flask` | Os pacotes não foram instalados no venv. Confirme que o prompt mostra `(venv)` e rode o passo 8 de novo. |
| `Set-ExecutionPolicy ... substituída por uma política definida em um escopo mais específico` | Pode ignorar. A política já está liberada pelo PyCharm e o `Activate.ps1` funciona. |
| `a execução de scripts está desabilitada neste sistema` | Rode o passo 5 e depois o `Activate.ps1` de novo. |
| Erro ao instalar `numpy` ou pedido de "Microsoft Visual C++" | Isso não vem deste projeto. Veja a seção 8. |
| `dotenv` não encontrado | O pacote é `python-dotenv`, que se importa como `dotenv`. Rode o passo 8 dentro do venv. |
| `Address already in use` | A porta 5000 já está em uso. Feche o outro programa ou troque `port=5000` por `port=5001` no `run.py`. |
| `Não foi possível consultar a base de alimentos agora` | Verifique a internet, o antivírus ou o firewall. |
| `Limite de consultas da base USDA atingido` | Aguarde alguns minutos ou cadastre sua chave gratuita (seção 4.1). |
| `A chave da base USDA foi recusada` | Confira `USDA_API_KEY` no `.env`: sem espaços e sem aspas. |
| Frutas não aparecem na busca | Pesquise pelo nome em português (lista em `/frutas`) ou em inglês (ex.: `jackfruit`). A busca livre consulta a base USDA. |
| Fotos aparecem como ilustração com emoji | Normal quando a Commons não responde ou não tem foto desse item. Para usar foto sua, veja a seção 6.3. |
| Página de frutas demora para mostrar as fotos | As fotos vêm uma de cada vez da Commons, na primeira visita. Depois ficam guardadas em memória. |
| `Na porção` mostra `—` | O produto não informa esse valor. Não há como calcular. |
| `O servidor de e-mail recusou o usuário ou a senha` | Confira `MAIL_USERNAME` e `MAIL_PASSWORD`. No Gmail, use a senha de app, sem espaços. |
| `Não foi possível conectar ao servidor de e-mail` | Confira `MAIL_SERVER`, `MAIL_PORT` e a internet. Veja se o antivírus não está bloqueando o envio. |
| `O envio de e-mail ainda não foi configurado` | Normal se você não configurou o e-mail (seção 4.2). O PDF continua funcionando. |
| `py` não é reconhecido | Use `python -m venv venv` no lugar do passo 6. |
| `Expand-Archive` não encontra o arquivo | Confirme o caminho do zip no passo 2. Se você baixou duas vezes, o nome pode ter "(1)". |
| `ModuleNotFoundError: No module named 'jsonify'`, ou um `app/__init__.py` que você não reconhece | Você rodou o `run.py` de outro projeto. Confirme a pasta com o passo 4. |

---

## 8. Projeto `Analyse_police` na mesma pasta day-96

Se você já tem um projeto `Analyse_police` em `day-96`, ele é separado deste. O erro de **numpy** vem de lá:

- O `requirements.txt` dele pina `numpy==2.2.6`. No Windows, não existe pacote pronto desse numpy para **Python 3.14** (a versão que aparece no PyCharm). Por isso, o pip tenta compilar e falha.
- Testei com o pip para Windows e Python 3.14: a versão `numpy==2.3.5` tem pacote pronto. `pandas==2.3.3` também tem.

Duas opções para o projeto `Analyse_police`:

1. Troque no `requirements.txt` dele a linha `numpy==2.2.6` por `numpy==2.3.5`, e instale de novo.
2. Ou instale o Python 3.13 e crie o venv com `py -3.13 -m venv venv`.

Não reaproveite o venv antigo dele para este projeto. Use sempre o venv criado no passo 6.

---

## 9. Limitações conhecidas (para estudo)

- **Busca livre:** um nome fora da lista vai direto à base USDA, então funciona melhor em inglês. Termos em português que não estão na lista podem trazer resultados pouco úteis. Para melhorar a busca de um item, acrescente-o em `app/alimentos_naturais.py` com a consulta em inglês.
- **Nomes em inglês:** os alimentos da USDA aparecem com nome em inglês. Os valores são por 100 g.
- **Sem tradução automática:** a descrição e a categoria dos alimentos da USDA não são traduzidas.
- **Fotos e ilustrações:** as fotos da Commons dependem da internet e da disponibilidade da base. Foto própria em `static/fotos` tem prioridade.
- **Classificações de referência:** os limites seguem a rotulagem brasileira e servem para ler o rótulo. Não são uma dieta prescrita.
- **Formulário de e-mail sem proteção contra abuso** (como limite de envios). Em um site real, isso deve ser adicionado.
- **`SECRET_KEY`** do `.env.example` é só um exemplo. Troque-a antes de publicar o site.
- **Servidor de desenvolvimento** do Flask (`python run.py`) não é adequado para produção.
