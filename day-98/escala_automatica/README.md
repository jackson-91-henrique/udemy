# Escala · Automação de plantões

Sistema em Flask que monta a escala de plantões médicos automaticamente,
respeitando descanso, férias e trocas com acordo mútuo.

## Recursos

- Geração automática da escala (turnos normal, longo e noturno)
- Confirmação da escala ou ajuste manual de cada plantão
- Regra de descanso de 2 dias e férias/afastamentos respeitados
- Trocas de plantão com senha dos dois médicos quando necessário
- Cadastro de médicos com nome, CRM (número e UF), especialidade e senha
- Remoção de médicos do cadastro (ou arquivamento, quando há histórico)
- Alteração de senha pelo próprio médico, informando a senha atual
- Painel de médicos com horas no mês, última folga e próximo plantão
- Download da escala em PDF ou TXT

## Como usar

1. **Painel:** escolha o mês, clique em **Gerar escala automática** e depois em **Confirmar escala**.
   Gerar refaz apenas as propostas automáticas: confirmados, trocas e ajustes manuais são mantidos.
2. **Ajustar:** clique em **Ajustar** em um plantão para trocar o médico. A regra de descanso é
   verificada antes de salvar.
3. **Trocas:** escolha um plantão e quem vai assumir. Se alguém trabalhou nos últimos 3 dias,
   a troca pede a senha dos dois médicos. Plantões que já aconteceram não podem ser trocados.
4. **Médicos:**
   - **Novo médico:** preencha nome, número do CRM, UF, especialidade e senha inicial.
     CRM repetido é recusado. Depois de cadastrar, gere a escala para incluí-lo nos plantões.
   - **Alterar senha:** informe a senha atual e a nova (8 a 64 caracteres, diferente da atual).
     É opcional para cada médico.
   - **Remover:** pede confirmação. Médico sem plantões ou trocas registrados é excluído.
     Médico com histórico é arquivado: sai das listas, mas o histórico é mantido.
     Nos dois casos, os plantões futuros dele viram vagas; clique em **Gerar escala** para redistribuí-las.

## Regras de senha

- Cadastro e alteração: de 8 a 64 caracteres.
- As senhas são guardadas com hash (nunca em texto puro).
- A senha de cada médico é a que vale nas trocas de plantão.

## Estrutura

```
escala_automatica/
├── app/          núcleo: modelos, regras, algoritmo, cadastro, serviços, exportação, seed
├── api/          rotas JSON (/api)
├── web/          rotas das páginas e downloads
├── templates/    páginas HTML (Jinja2)
├── static/       css, js, img, favicon
├── docs/         regras do algoritmo e endpoints da API
├── instance/     banco SQLite (criado automaticamente)
├── tests/        testes automatizados (pytest)
├── run.py        ponto de entrada
├── pytest.ini
├── requirements.txt
└── .gitignore
```

## Dados de demonstração

- 16 médicos, todos com a senha `123456`. Essa senha é de demonstração e tem 6 caracteres,
  de antes da regra de 8. Ao alterá-la, a nova precisa ter 8 ou mais.
- Dr. Henrique Alves com afastamento de 20 a 22 de dezembro de 2026
- Dra. Carla Mendes com férias de 05 a 19 de janeiro de 2027
- Escala do mês atual gerada e confirmada na primeira execução

## Limitações conhecidas

- **Não há tela de login.** Quem acessa o site consegue alterar senhas e remover médicos.
  Use o sistema apenas em rede local ou em ambiente de teste.
- Não há limite de tentativas na senha atual.
- `ESCALA_SECRET_KEY` está reservada para quando houver sessões de login; hoje não é usada.

## Variáveis de ambiente (opcionais)

- `ESCALA_DATABASE_URL`: outro banco de dados (padrão: `instance/escala.db`)

## Testes

```
python -m pytest -v
```


# 1) Ir para a pasta onde o projeto fica
cd C:\dev\codigo\udemy\day-98

# 2) Apagar o banco antigo (os CRMs mudaram de formato; o banco é recriado com os dados de exemplo)
Remove-Item -Force .\escala_automatica\instance\escala.db -ErrorAction SilentlyContinue

# 3) Extrair a versão nova por cima do projeto (o venv não está no ZIP e é preservado)
Expand-Archive -Path "$HOME\Downloads\escala_automatica_v3.zip" -DestinationPath "C:\dev\codigo\udemy\day-98" -Force

# 4) Entrar no projeto e ativar o venv que já existe
cd .\escala_automatica
.\venv\Scripts\Activate.ps1

# 5) Rodar os testes (devem passar 48 de 48)
python -m pytest -v

# 6) Subir o site
python run.py






Dra. Ana Souza
de 123456
para 
12345678
para analise de funcionalidade

Jackson Henrique
12345678

Jackson
12345678

demais senhas e 123456

