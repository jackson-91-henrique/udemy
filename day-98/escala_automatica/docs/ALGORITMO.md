# Regras e algoritmo da escala

## Turnos e demanda

| Turno | Horário | Horas | Demanda por dia |
|---|---|---|---|
| Normal | 08:00–16:00 | 8 | 1 |
| Longo | 07:00–19:00 | 12 | 1 |
| Noturno | 19:00–07:00 | 12 | 1 |

A demanda está em `app/constantes.py` (`DEMANDA_POR_DIA`). Com 16 médicos,
essa configuração deixa folga para cobrir férias sem criar vagas abertas.

## Regra 1: descanso mínimo de 2 dias

Um médico não pode assumir um plantão se já tiver plantão nos 2 dias antes
ou nos 2 dias depois. Exemplo: plantão no dia 9 bloqueia os dias 7, 8, 10 e 11.
Liberado a partir do dia 12. Essa regra vale sempre, inclusive com senha.

## Regra 2: alerta de troca com senha dupla

Se qualquer médico envolvido na troca (quem cede ou quem assume) trabalhou
nos últimos 3 dias antes do plantão, a troca só é aceita quando:

- o Usuário 1 (quem cede) informa a senha dele; e
- o Usuário 2 (quem assume) informa a senha dele.

Sem as duas senhas, a API responde `SENHAS_NECESSARIAS` e a tela pede os campos.
Em vaga aberta não há quem ceda, então a regra 2 não se aplica; a regra 1 continua valendo.

## Trocas de plantões passados

Plantões que já aconteceram não podem ser trocados (`PLANTAO_PASSADO`).

## Férias e afastamentos

Um médico em férias ou afastamento não recebe plantão nas datas do período.

## Algoritmo de geração

Gulosa e determinística, dia a dia, do primeiro ao último dia do mês:

1. Remove apenas as propostas automáticas do mês. Confirmados, trocas e
   ajustes manuais são mantidos e contam como turnos já ocupados.
2. Para cada dia e turno (começando pelos mais longos), calcula quantos
   plantões faltam.
3. Para cada vaga, filtra os médicos elegíveis (regra 1 e férias).
4. Escolhe o elegível com a menor chave: `(horas no mês, -dias desde o último
   plantão, nome)`. Assim distribui a carga e prioriza quem está mais descansado.
5. Se ninguém é elegível, cria uma **vaga aberta** para ajuste manual.

## Confirmação e ajuste manual

- **Gerar** cria propostas automáticas.
- **Confirmar** marca as propostas com médico como confirmadas.
- **Ajustar** troca o médico de um plantão. Antes de salvar, a regra 1 é checada.

## Saídas

PDF e TXT com a escala do mês e as horas trabalhadas por médico.

## Cadastro, remoção e senhas

- **Cadastro:** nome (3 a 120 caracteres), CRM no formato `CRM/UF NÚMERO` (ex.: `CRM/SP 123456`),
  especialidade (padrão "Clínica geral") e senha de 8 a 64 caracteres. CRM repetido é recusado.
- **Remoção:** se o médico não tem plantões passados nem trocas, é excluído. Se tem, é
  arquivado: sai das listas e dos cálculos futuros, mas o histórico fica preservado.
  Em ambos os casos, os plantões futuros dele viram vagas automáticas e propostas,
  e "Gerar escala" as redistribui.
- **Senha:** o próprio médico altera a senha informando a atual. A nova precisa ter 8 a 64
  caracteres e ser diferente da atual. Não há troca obrigatória: é opcional.
