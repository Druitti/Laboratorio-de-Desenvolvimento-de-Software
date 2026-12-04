# Lab05 — Apresentação de 10 minutos

**Pergunta.** Como o modo de journal do SQLite altera a vazão e as latências de
leitura e escrita? O contraste é WAL contra DELETE, com cargas sintéticas e
um banco novo por execução.

## 0:00–2:30 · Ferreira · Pergunta e desenho

- Explique como o DELETE preserva dados para rollback e como o WAL registra
  alterações antes do checkpoint. Ambos foram medidos com `synchronous=FULL`.
- Mostre as quatro combinações de modo e carga. Cada rodada mede as quatro em
  ordem sorteada. O experimento mede um processo em um único ambiente por coleta.
- Apresente o ambiente proposto (SQLite 3.54.1 em Apple M5, SSD/APFS) e
  identifique o ambiente dos dados mostrados. As figuras abaixo são de
  Windows/NTFS, a replicação.
- Mostre que a coleta no ambiente proposto (300 execuções por condição,
  `lab05/data/s02-macos/f3_razao.png`) confirmou o piloto: 4,79× na escrita,
  3,19× com F_FULLFSYNC, 2,71× na leitura por consulta e 1,01× na transação
  única. O sentido do efeito se repete no Windows; a magnitude, não.

## 2:30–5:30 · Santiago · Coleta, validação e demonstração

- Mostre a semente, as duas rodadas de aquecimento, a carga por execução e a
  regra de continuidade após 30 rodadas.
- Rode o comando abaixo na raiz. Prepare as dependências antes da apresentação.
  Troque `demo-lab05` por uma pasta nova caso já exista.

```bash
python -m lab05.reproduce --profile demo --output-dir demo-lab05 --storage "Volume local" --notes "Demonstração com carga reduzida"
```

- Abra `demo-lab05/collection.csv` e localize `round`, `order_in_round`,
  `journal_mode`, `operations`, `ops_per_second` e `p95_ms`. Mostre que
  existem quatro linhas por rodada e que as rodadas de aquecimento ficaram fora.
- Abra `environment.json` e mostre versão do SQLite, semente, cargas e
  descartes. Se houver uma falha de validação, mostre os arquivos da
  [coleta local registrada](../../lab05/data/s02-windows/) e explique o erro.
- Mostre `f3_razao.png` da demonstração para ilustrar o comando. O tamanho
  reduzido serve para verificar o fluxo durante a apresentação.

## 5:30–9:00 · Tavares · Poder, efeitos e limites

**Por que começar em n = 100?** F4 mostra o poder para detectar uma diferença
de 5% no cenário contaminado. O plano fixa 80% como meta e considera 0,025
como pior limiar de Holm para as duas hipóteses principais.

![F4 — Poder por tamanho amostral](figuras/f4_poder.png)

**Quanto mudou a vazão?** F3 mostra a razão geométrica WAL/DELETE e o
intervalo de confiança de 95%. O valor 1 marca vazões iguais. Na coleta local
com 100 execuções por condição, a razão foi de **3,84×** na escrita (IC 95%
3,76–3,91), **11,21×** na leitura por consulta (11,05–11,37) e **0,99×** na
leitura em transação única (0,97–1,01). Os dois testes principais rejeitaram
as hipóteses nulas após Holm. Na leitura em transação única, o intervalo
inclui 1.

![F3 — Razões na coleta Windows](../../lab05/data/s02-windows/f3_razao.png)

**O desempenho mudou ao longo da sessão?** F5 divide a vazão pela mediana
da condição. Mostre eventuais quedas em rodadas próximas e mencione a
comparação por rodada como verificação de sensibilidade.

![F5 — Deriva na coleta Windows](../../lab05/data/s02-windows/f5_deriva.png)

## 9:00–10:00 · Trio · Fechamento

- Retome a diferença entre a magnitude do efeito e a decisão dos testes.
- Relacione a cauda das latências à experiência de usuários que fazem operações
  interativas. O benchmark usa operações locais sem concorrência de rede.
- Antes da apresentação, façam uma passagem cronometrada, testem o comando
  no computador que será usado e deixem as três figuras abertas.
