# paleta_fotos

Envie uma imagem e veja as cores distintas nela, inclusive as dos degradês. Escolha as cores ou o conjunto que quer guardar. Apague o que não quer mais. Não precisa de login.

## Como a extração funciona
1. A imagem é reduzida para 300 pixels.
2. Tons vizinhos são agrupados em blocos de 16 níveis por canal, para que um degradê vire poucos grupos.
3. Cada grupo recebe a cor média real dos seus pixels.
4. Grupos com menos de 0,02% da imagem são descartados (ruído de compressão).
5. Um grupo só entra na lista se for pelo menos `tolerancia` unidades diferente (escala RGB de 0 a 441) de todos os já escolhidos. O padrão é 30, e o usuário ajusta pelo controle da tela.
6. Transparência vira fundo branco, e não entra como cor.

O limite técnico é `MAX_CORES` em `app/config.py` (200).

## Como apagar
- **Cores salvas:** marque as cores e clique em "Apagar cores selecionadas".
- **Conjunto inteiro:** marque "Selecionar conjunto". Todas as cores do conjunto são marcadas junto, e o botão do conjunto passa a dizer "Apagar conjunto". Clique nele para apagar o conjunto inteiro.
- **Algumas cores de um conjunto:** marque só essas cores. O botão mostra quantas são e tira só elas do conjunto. Se você marcar todas as cores à mão, o conjunto fica marcado e passa a ser apagado inteiro.
- **Vários conjuntos de uma vez:** marque "Selecionar conjunto" nos conjuntos desejados e clique em "Apagar conjuntos selecionados", no fim da seção.
- **Paletas prontas:** não podem ser alteradas nem apagadas.

Todas as exclusões pedem confirmação e não podem ser desfeitas.

## Rotas
| Método | Rota | Função |
|---|---|---|
| GET | / | Página inicial |
| GET/POST | /registro | Criar conta (opcional) |
| GET/POST | /entrar | Entrar |
| GET | /sair | Sair |
| POST | /api/extrair | Recebe `imagem` e `tolerancia` e devolve as cores e quais já estão salvas |
| GET | /api/cores | Lista as cores salvas |
| POST | /api/cores/salvar | Salva as cores escolhidas (JSON: `cores`) |
| POST | /api/cores/apagar | Apaga cores salvas (JSON: `cores`) |
| GET | /api/paletas | Lista as paletas |
| POST | /api/paletas/salvar | Salva um conjunto como paleta (JSON: `cores`) |
| POST | /api/paletas/apagar | Apaga conjuntos salvos (JSON: `ids`) |
| POST | /api/paletas/<id>/cores/apagar | Tira cores de um conjunto salvo (JSON: `cores`) |
