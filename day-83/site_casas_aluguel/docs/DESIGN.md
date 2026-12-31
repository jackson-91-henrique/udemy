# Design do site · como as lições do Dia 65 foram aplicadas

Este documento liga cada princípio das aulas de **Web Design** (Dia 65) às decisões concretas do site **Alugue Sua Casa**. Serve de checklist para revisar a interface e para explicar o projeto em uma apresentação.

## 1. Teoria das cores

| O que a aula ensina | Como foi aplicado |
|---|---|
| Cada cor transmite uma mensagem (azul = confiança, verde = crescimento e segurança). | Azul é a cor principal (`--cor-primaria`): o site lida com dinheiro e moradia, então confiança vem primeiro. |
| Combinações **análogas** (vizinhas no círculo cromático) são harmoniosas e servem para o corpo do site. | A paleta vai do **azul ao teal**. Essas cores são vizinhas, então o site parece coeso. |
| Cores **complementares** chamam atenção, mas não devem ser usadas em textos longos. | Não há texto em cor complementar. O coração dos favoritos é o único elemento com cor de contraste forte. |
| Amarelo chama muito a atenção e cansa a leitura em áreas grandes. | O amarelo não aparece em blocos de texto. |
| Use 2 ou 3 cores no máximo. | Paleta principal: azul, teal e neutros (cinzas azulados). Verde e vermelho aparecem nos status e nas mensagens de sucesso e erro. |
| Ferramentas: Adobe Color e colorhunt.co para escolher a paleta. | As cores foram escolhidas a partir do círculo cromático (análogas), sem exagero. |

**Status com cor semântica**

- **Verde** = "Casa para alugar" (pode procurar, está livre).
- **Vermelho suave** = "Casa alugada" (ocupada, sem alarde).

## 2. Tipografia

| O que a aula ensina | Como foi aplicado |
|---|---|
| Serifa transmite autoridade e tradição; sans-serif transmite modernidade e clareza. | Títulos em **Playfair Display** (serifa, sofisticada). Textos em **Source Sans 3** (sans humanista, muito legível). |
| Fontes humanistas são mais legíveis em blocos de texto. | O corpo do texto usa a família humanista. |
| No máximo **duas fontes** por design. | Só duas famílias em todo o site. |
| Contraste por serifa x sans e por peso (negrito x fino). | Título em serifa com peso 700; texto em sans com peso 400; rótulos em 700. |
| Espaço entre letras e altura de linha ajudam a leitura. | `line-height: 1.6` no corpo e `letter-spacing` leve nos títulos. |

## 3. Hierarquia

A aula diz que a informação mais importante deve ser vista primeiro, usando tamanho e cor.

- Na **lista de casas**, o preço vem em destaque (fonte maior, cor primária).
- No **detalhe**, a ordem é: fotos → título → preço → botões de contato.
- O **botão principal** (Ligar, Buscar, Publicar) é o único preenchido com gradiente. Os secundários são contornados. Isso orienta o clique sem enganar.

## 4. Layout e largura de linha

- Parágrafos têm `max-width: 60ch`, perto da faixa de 40 a 60 caracteres por linha que a aula recomenda.
- Os blocos ficam separados por espaço generoso (`bloco`, `secao-cabecalho`).
- A grade de cartões usa `auto-fill`, então se adapta ao tamanho da tela.

## 5. Alinhamento

- Todo texto de um bloco começa na mesma borda esquerda (títulos, descrições, rótulos).
- O formulário usa duas colunas com o mesmo início de linha, o que deixa a tela mais "desenhada".
- Os rótulos ficam acima dos campos, alinhados à esquerda.

## 6. Espaço em branco

- Cards com respiro interno (`padding: 1.5rem`) e espaço entre eles (`gap: 1.5rem`).
- O formulário de anúncio é dividido em **5 seções** com espaço entre elas, para não sobrecarregar.
- A área de contato tem espaço próprio e fica "grudada" ao rolar a página (sticky), sem competir com o texto.

## 7. Design de interface (UI)

- **Consistência**: a mesma barra de navegação e o mesmo rodapé em todas as páginas. Botões, badges e chips têm sempre o mesmo visual.
- **Padrão de leitura em Z/F**: logo no canto superior esquerdo, menu na sequência e ação principal no canto superior direito. O conteúdo começa à esquerda.
- **Público**: pessoas que procuram moradia (com pressa, no celular) e pessoas que querem alugar a casa. Por isso o tom é acolhedor e a linguagem é simples.

## 8. Experiência do usuário (UX)

| Princípio | Aplicação |
|---|---|
| **Simplicidade** | Busca rápida na página inicial. Filtros só aparecem quando fazem sentido (campo de bairro na busca por bairro, faixa de valor na busca por valor). |
| **Consistência** | Mesmas ações (Editar, Marcar como alugada, Remover) aparecem do mesmo jeito no painel e no detalhe. |
| **Feedback** | Mensagens de sucesso e erro depois de cada ação, com botão para fechar. Erros aparecem perto do campo que precisa de correção. |
| **Desfazer e cuidado** | Remover anúncio pede confirmação clara ("Essa ação não pode ser desfeita"). Marcar como alugada pode ser revertido com um clique. |
| **Acessibilidade** | Labels em todos os campos, foco visível no teclado, link "Pular para o conteúdo", botões com texto descritivo, respeito à preferência de movimento reduzido. |

## 9. Design para todas as plataformas

- Grade responsiva: quantas colunas couberem na tela (em geral 3 no desktop, 2 em tablets e 1 no celular).
- No celular, o menu vira um botão **☰** e os botões ocupam a largura toda (alvos de toque grandes).
- A imagem do hero aparece antes do texto no celular.
- O painel de contato deixa de ser "sticky" em telas menores, para não cobrir o conteúdo.

## 10. Não use seu poder para o mal (dark patterns)

A aula mostra padrões que enganam o usuário. O site evita todos eles:

| Dark pattern (exemplo da aula) | Como o site faz |
|---|---|
| Esconder a opção de cancelar (o "fio de cabelo" do anúncio). | "Remover anúncio" fica visível no painel e no formulário, com o texto claro. |
| Opção que custa mais escondida (Express Delivery em destaque). | Não há cobrança nem upsell. Os botões têm o mesmo peso visual. |
| Caixa marcada por padrão para aceitar algo. | Não há checkbox de marketing marcada. A única marcação padrão é "Não informar" nos campos opcionais. |
| Texto confuso em formulário. | Os rótulos são curtos e objetivos. Os campos opcionais dizem que são opcionais. |
| Informação escondida ou fora de ordem (lista alfabética no seguro). | Os campos seguem uma ordem lógica: identificação → imóvel → estrutura → aluguel → fotos. |

## 11. Teste com usuários

A aula recomenda testar com pessoas reais, não só com quem fez o projeto. Sugestões de teste:

1. Peça para alguém encontrar uma casa em um bairro específico. Quanto tempo leva?
2. Peça para cadastrar uma casa só com o nome do lugar. Ela entende que a localização é opcional?
3. Peça para marcar uma casa como alugada e depois remover o anúncio. Ela acha os botões sem ajuda?
4. Teste no celular com uma mão só.

## Resumo dos "cinco pontos" da aula

1. **Hierarquia**: preço e título primeiro, detalhes depois.
2. **Layout**: blocos separados, linhas curtas, grade responsiva.
3. **Alinhamento**: textos e campos começam na mesma linha.
4. **Espaço em branco**: cards e seções com respiro.
5. **Público**: tom acolhedor, pensado para quem procura moradia e para quem anuncia.
