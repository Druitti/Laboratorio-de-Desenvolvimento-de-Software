# Laboratorio de Experimentacao de Software

## Lab05 — SQLite em operação: journal WAL × rollback

[Proposta da S01](docs/lab05/proposta.md) · [Ameaças e medição](docs/lab05/ameacas-medicao.md) ·
[Documento (rascunho final)](docs/lab05/documento.md) · [Coleta e reprodução](lab05/README.md#coleta-completa-e-reprodução-77-e-82) ·
[Roteiro da apresentação](docs/lab05/apresentacao.md) ·
[GitHub Projects](https://github.com/users/Druitti/projects/5).

Experimento controlado com o SQLite 3.54.1 rodando localmente. Papéis: Ferreira,
planejamento e método (#74); Santiago, instrumentação (#75); Tavares, análise (#76).

```bash
python -m lab05.pilot
```

## Lab04 — Simulação e comparação de testes

[Cenário, hipóteses e dados reais](docs/lab04/cenario-dados.md) ·
[Simulação e testes](lab04/README.md) ·
[Q1/Q2: erro tipo I e poder por tamanho amostral](docs/lab04/q1-q2.md) ·
[Q3: assimetria e outliers](docs/lab04/q3-robustness.md) ·
[Roteiro oral de Santiago](docs/lab04/apresentacao-santiago.md) ·
[Roteiro oral de Ferreira](docs/lab04/apresentacao-ferreira.md) ·
[GitHub Projects](https://github.com/users/Druitti/projects/5).

Cenário P1: tempo até o merge de PRs com e sem bot de revisão, comparado por
t de Welch e Mann–Whitney. Ferreira: #61; Santiago: #62; Tavares: #63.

```bash
python -m pip install -r lab04/requirements.txt
python -m lab04 --seed 42 --n-per-group 30 --repetitions 10000
```

O segundo comando valida a amostra, gera as simulações/resultados e abre o dashboard.

## Lab03 — Mineração DORA

[Planejamento de todas as sprints](docs/lab03/planejamento.md) ·
[Divisão da S01](docs/lab03/divisao-s01.md) ·
[Seleção e metadados](lab03/README.md) ·
[Contrato de integração](docs/lab03/contrato-integracao.md) ·
[Introdução e hipóteses](relatorio/lab03/introducao.md).

Janela: 01/01/2025 a 01/01/2026 (fim exclusivo, UTC). Ferreira: #41;
Santiago: #42; Tavares: #43. Candidatos de #41 ainda dependem das coletas
históricas de #42/#43 para compor a amostra de 100 repositórios elegíveis.

## Relatório do Projeto 3 — Lab03

[Word editável](relatorio/Relatorio_Projeto_3_Lab03.docx) ·
[Resultados e análises](lab03/results/s02-dataset-300/resultados.md).

Relatório técnico dos resultados exploratórios de 300 repositórios na janela de
2025. A validação independente da heurística corretiva e o consenso entre os
avaliadores permanecem pendentes nesta versão.

## Relatório Final do Lab02

[PDF](relatorio/lab02/Lab02_Relatorio_Final.pdf) ·
[Word editável](relatorio/lab02/Lab02_Relatorio_Final.docx) ·
[Roteiro de apresentação](relatorio/lab02/roteiro_apresentacao.md) ·
[Reprodução e fontes](relatorio/lab02/README.md).
Responsável: Gabriel Ferreira Amaral (`Druitti`), issue #40.

Repositorio do grupo para a disciplina **Laboratorio de Experimentacao de Software** (PUC Minas).

## Lab01 — Caracteristicas de repositorios populares + Setup do Kanban

### Links

- Repositorio: https://github.com/Druitti/Laboratorio-de-Desenvolvimento-de-Software
- GitHub Projects (v2) (https://github.com/users/Druitti/projects/5)
- Processo / WIP: [docs/processo-kanban.md](docs/processo-kanban.md)

### Divisao por integrante (trio)

| Papel | Label | RQs / foco S01 |
|---|---|---|
| A | `integrande-gabriel` | Setup (#2), query base (#1), RQ01+RQ02 (#3), integracao (#6) |
| B | `Integrante-gabriel santiago` | RQ03+RQ04 (#4); S02 paginacao (#7) |
| C | `Integrante-C` | RQ05+RQ06 (#5); S02 snapshot (#8) |

Enquanto o grupo estiver com uma pessoa, todas as Issues S01 ficam com Assignee `Druitti`.

### Fonte RQ05 (linguagens populares)

[TIOBE Index](https://www.tiobe.com/tiobe-index/) — referencia unica mantida em todo o Lab01.

### Como rodar (Lab01S01)

```bash
pip install -r requirements.txt
# Autenticacao: gh auth login  OU  defina GITHUB_TOKEN no ambiente / .env
python src/collect_repos.py          # top 100 repos + metricas RQ01-06
python src/validate_sample.py        # validacao rapida (amostra 5-10)
```

Saida local em `data/` (ignorada pelo git).

### Commits e Issues

Todo commit de trabalho referencia a Issue (`#N ...`). A correcao e feita a partir do board.

## Lab02 — Assistentes de IA vs. codificacao manual

- Divisao do trio: [docs/lab02/divisao-lab02.md](docs/lab02/divisao-lab02.md)
- Desenho do experimento: [docs/lab02/desenho-experimento.md](docs/lab02/desenho-experimento.md)
- Ambiente (Python, pytest, Radon, assistente de IA): [docs/lab02/ambiente.md](docs/lab02/ambiente.md)
- Katas: [lab02/katas/README.md](lab02/katas/README.md)

### Lab02S01 — Issues

| Issue | Responsavel | Entrega |
|---|---|---|
| #12 | Ferreira (`Druitti`) | Desenho + 6 katas com testes |
| #13 | Santiago (`gabsant07`) | Script de cronometragem / CSV |
| #14 | Tavares (`Tavaresds1`) | Ambiente + Radon |

```bash
pip install -r requirements.txt
pytest lab02/katas/reference/test_reference.py -q   # valida gabarito (grupo)
cd lab02/katas/k1_merge_intervals && pytest -q      # trial (deve falhar ate implementar)
```

### Cronometragem dos trials (Issue #13)

Execute o comando abaixo na raiz do projeto e mantenha o terminal aberto durante o trial:

```bash
python lab02/scripts/timer_trial.py --integrante gabsant07 --kata k1_merge_intervals --tratamento com_ia
```

Valores aceitos em `--tratamento`: `com_ia` e `sem_ia`. O script verifica os testes
automaticamente, encerra ao atingir o green ou após 35 minutos e acrescenta o resultado em
`lab02/data/trials.csv`. Trials que não atingem o green são registrados como censurados.

Os arquivos `kata.py` começam incompletos de propósito e devem ser implementados durante cada
trial. Interromper com `Ctrl+C` cancela a execução sem registrar uma medição inválida. Instruções
detalhadas: [lab02/scripts/README.md](lab02/scripts/README.md).

### Métricas estáticas dos trials (Issue #14)

Logo após o trial terminar, antes de o próximo integrante sobrescrever o mesmo `kata.py`, rode:

```bash
python lab02/scripts/static_metrics.py --integrante gabsant07 --kata k1_merge_intervals --tratamento com_ia --mi
```

O script calcula LOC e complexidade ciclomática (via Radon) do `kata.py` medido, adiciona
opcionalmente o Índice de Manutenibilidade (`--mi`) e acrescenta o resultado em
`lab02/data/static_metrics.csv`. Detalhes e a decisão sobre duplicação de código:
[docs/lab02/ambiente.md](docs/lab02/ambiente.md).

### Lab02S03 — Análise RQ1/RQ2 (Ferreira, #35)

```bash
pip install -r lab02/requirements-analysis.txt
python lab02/scripts/analyze_rq1_rq2.py
python -m pytest lab02/scripts lab02/katas/reference -q
```

[Relatório e interpretação de RQ1/RQ2](lab02/data/Relatorio_RQ01_RQ02.md),
com [CSVs e JSON reproduzíveis](lab02/data/analise_rq1_rq2/).
Wilcoxon usa três pares (medianas por participante): RQ1 tem p = 0,125;
RQ2 não tem variação, pois todos os trials passaram em todos os testes.

### Lab02S03 — Dashboard (Issue #16)

```bash
python lab02/scripts/dashboard.py
```

Lê `lab02/data/trials.csv` e `lab02/data/static_metrics.csv` e gera, em
`lab02/dashboard/`, os gráficos comparando `com_ia` vs `sem_ia` (tempo, taxa de
sucesso e métricas estruturais, com mediana/IQR) e um resumo estatístico em
markdown. Detalhes e instruções de reprodução:
[lab02/dashboard/README.md](lab02/dashboard/README.md).
