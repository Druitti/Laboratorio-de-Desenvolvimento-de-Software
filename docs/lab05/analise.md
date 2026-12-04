# Lab05S02 — Análise: descritiva, testes e tamanho do efeito (#78)

Complementa a [proposta](proposta.md) (#74) e o [plano de análise](plano-analise.md) (#76). Papel C
(Análise e Impacto): Tavares. As tabelas da seção 3 são geradas por `python -m lab05.tables` a partir de
`analysis.json`, e não são digitadas à mão.

## 1. Dados e ambiente

| Item | Valor |
|---|---|
| Pasta versionada | [`lab05/data/s02-windows/`](../../lab05/data/s02-windows/) (`collection.csv`, `sensitivity.csv`, `environment.json`, `analysis.json`, figuras) |
| Execuções analisadas | 100 por condição (400 principais e 200 de sensibilidade), mais 12 de aquecimento descartadas; nenhuma execução inválida |
| Software | SQLite **3.50.4**, via módulo `sqlite3` do Python 3.14.7 |
| Ambiente | Windows 11, AMD64 com 16 CPUs lógicas, SSD NVMe com NTFS; ociosidade e perfil de energia **não verificados** |
| Configuração fixa | `synchronous=FULL`, `page_size=4096`, `fullfsync=0`, banco novo por execução, ordem das condições sorteada (semente 5) |
| Cargas | Escrita: 1.000 transações de 1 INSERT de 100 bytes. Leitura: 20.000 consultas por chave primária numa tabela de 10.000 linhas |

**Diferença em relação à proposta.** A proposta previa o SQLite 3.54.1 num Apple M5 com APFS. Esta coleta
é a execução local em Windows/NTFS prevista no [README](../../lab05/README.md); a coleta no Mac foi feita
depois, em #84, e seus resultados estão na seção 7 do [documento](documento.md). Todos os resultados abaixo valem para este ambiente. Como o código recebe a pasta de dados como
argumento, a coleta do Mac passa pelos mesmos comandos (seção 8).

## 2. Métricas, escalas e famílias de testes

- **Escala:** vazão e latências estão em escala de razão. Por isso a comparação é feita em log, e o efeito
  é a razão entre as médias geométricas (WAL/DELETE).
- **Família principal (Holm, 5%):** vazão de escrita e vazão de leitura com 1 transação por consulta.
  Teste primário fixado antes da coleta: Welch em log na escrita e Mann–Whitney na leitura. O outro teste
  é sempre reportado.
- **Família de sensibilidade (Holm próprio):** leitura em transação única. A escrita com `fullfsync=1` só
  existe no perfil macOS, então não está nesta coleta.
- **Latências (p50, p95, p99 e máximo):** o plano fixou só descrição e IC por bootstrap, porque o
  Mann–Whitney fica liberal quando os desvios diferem muito. Para atender à issue, acrescentamos um
  Mann–Whitney **exploratório**, com Holm por condição e fora das famílias acima. Ele não sustenta
  conclusões sozinho.

## 3. Resultados

### Estatística descritiva da vazão

| Condição | Modo | n | Média | DP | Mediana | Q1 a Q3 |
| --- | --- | --- | --- | --- | --- | --- |
| Escrita (transações/s) | DELETE | 100 | 307 | 12,6 | 310 | 305 a 313 |
| Escrita (transações/s) | WAL | 100 | 1.183 | 88,9 | 1.198 | 1.184 a 1.214 |
| Leitura, 1 transação por consulta (consultas/s) | DELETE | 100 | 23.981 | 1.311 | 23.769 | 23.189 a 24.857 |
| Leitura, 1 transação por consulta (consultas/s) | WAL | 100 | 268.660 | 12.618 | 268.739 | 263.327 a 276.765 |
| Leitura, transação única (consultas/s) | DELETE | 100 | 961.576 | 60.015 | 959.670 | 920.238 a 1.013.233 |
| Leitura, transação única (consultas/s) | WAL | 100 | 954.462 | 78.365 | 962.587 | 925.788 a 1.005.262 |

### Testes e tamanho do efeito da vazão

| Condição | Razão WAL/DELETE (IC 95%) | Teste primário | p Welch (log) | p Mann–Whitney | p ajustado Holm (família) | Rejeita H0 | g de Hedges | P(WAL > DELETE) | p Wilcoxon por rodada |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Escrita (transações/s) | 3,84× (3,76 a 3,91) | Welch (log) | 3,0 × 10^-158 | 2,6 × 10^-34 | 6,0 × 10^-158 (principal) | sim | 19,4 | 1,00 | 3,9 × 10^-18 |
| Leitura, 1 transação por consulta (consultas/s) | 11,2× (11,1 a 11,4) | Mann–Whitney | 9,5 × 10^-271 | 2,6 × 10^-34 | 2,6 × 10^-34 (principal) | sim | 46,9 | 1,00 | 3,9 × 10^-18 |
| Leitura, transação única (consultas/s) | 0,991× (0,968 a 1,01) | Mann–Whitney | 0,40 | 0,99 | 0,99 (sensibilidade) | não | -0,118 | 0,500 | 0,70 |

### Normalidade da vazão em log

| Condição | p Shapiro–Wilk DELETE (log) | p Shapiro–Wilk WAL (log) |
| --- | --- | --- |
| Escrita (transações/s) | 1,4 × 10^-15 | 1,3 × 10^-16 |
| Leitura, 1 transação por consulta (consultas/s) | 0,0022 | 1,4 × 10^-4 |
| Leitura, transação única (consultas/s) | 0,0092 | 1,8 × 10^-11 |

### Latências (testes exploratórios)

| Condição | Latência | Mediana DELETE (ms) | Mediana WAL (ms) | Razão das medianas WAL/DELETE (IC 95%) | p ajustado (Holm exploratório) | Rejeita H0 |
| --- | --- | --- | --- | --- | --- | --- |
| Escrita | p50 | 3,18 | 0,819 | 0,258× (0,257 a 0,259) | 1,0 × 10^-33 | sim |
| Escrita | p95 | 3,49 | 0,952 | 0,272× (0,270 a 0,274) | 1,0 × 10^-33 | sim |
| Escrita | p99 | 3,85 | 1,05 | 0,272× (0,268 a 0,277) | 1,0 × 10^-33 | sim |
| Escrita | máximo | 9,68 | 2,87 | 0,296× (0,274 a 0,314) | 1,2 × 10^-30 | sim |
| Leitura, 1 transação por consulta | p50 | 0,0380 | 0,00350 | 0,0921× (0,0914 a 0,0923) | 8,1 × 10^-35 | sim |
| Leitura, 1 transação por consulta | p95 | 0,0650 | 0,00470 | 0,0723× (0,0691 a 0,0747) | 6,3 × 10^-34 | sim |
| Leitura, 1 transação por consulta | p99 | 0,100 | 0,00790 | 0,0786× (0,0756 a 0,0814) | 6,3 × 10^-34 | sim |
| Leitura, 1 transação por consulta | máximo | 0,381 | 0,0752 | 0,197× (0,161 a 0,223) | 6,0 × 10^-30 | sim |
| Leitura, transação única | p50 | 0,00100 | 0,00100 | 1,00× (1,00 a 1,00) | 1,0 | não |
| Leitura, transação única | p95 | 0,00140 | 0,00150 | 1,07× (0,933 a 1,07) | 1,0 | não |
| Leitura, transação única | p99 | 0,00180 | 0,00190 | 1,06× (0,947 a 1,09) | 1,0 | não |
| Leitura, transação única | máximo | 0,126 | 0,0439 | 0,348× (0,317 a 0,396) | 1,7 × 10^-29 | sim |

### Efeitos de ordem (Spearman)

| Carga | Modo | Execuções | ρ com a posição na rodada | ρ com o número da rodada |
| --- | --- | --- | --- | --- |
| Escrita | DELETE | 100 | -0,13 | 0,23 |
| Escrita | WAL | 100 | 0,051 | -0,019 |
| Leitura | DELETE | 100 | -0,049 | -0,47 |
| Leitura | WAL | 100 | -0,097 | -0,41 |

## 4. Interpretação de cada teste

| Teste ou medida | O que responde | Resultado nesta coleta |
|---|---|---|
| **Welch em log** (primário na escrita) | A média de log(vazão) difere entre os modos? Equivale a comparar médias geométricas e tolera variâncias diferentes (DP de 89 contra 13 na escrita). | p ≈ 3 × 10⁻¹⁵⁸. Rejeita H0-escrita. O valor só diz que a diferença não é acaso; o tamanho vem da razão. |
| **Mann–Whitney** (primário na leitura; confirmação na escrita) | Os postos das duas amostras diferem? Não assume normalidade. | p ≈ 2,6 × 10⁻³⁴ na escrita e na leitura por consulta. Com 100 contra 100 e nenhuma sobreposição, esse é o menor p possível, então o teste informa só que as distribuições estão separadas. Na transação única, p = 0,99: nada indica diferença. |
| **Shapiro–Wilk em log** | A normalidade em log vale? | Rejeitada nas seis células (p de 10⁻¹⁶ a 0,009), por execuções lentas ocasionais. Na escrita o piloto não rejeitava, e com n = 100 rejeita. O teste primário continua o pré-fixado, e o Mann–Whitney concorda, então a conclusão não depende de normalidade. |
| **Correção de Holm** | Mantém o erro de 5% na família inteira. | Família principal: as duas hipóteses seguem rejeitadas (p ajustado 6 × 10⁻¹⁵⁸ e 2,6 × 10⁻³⁴). Família de sensibilidade: p ajustado 0,99, sem rejeição. |
| **Razão das médias geométricas e IC de 95% (bootstrap)** | Quantas vezes o WAL é mais rápido, e com que precisão. | Escrita 3,84× (3,76 a 3,91). Leitura por consulta 11,2× (11,1 a 11,4). Transação única 0,991× (0,968 a 1,01). Os IC são estreitos (±2% ou menos); o da transação única cabe em 0,95 a 1,05, o efeito mínimo de interesse do plano. Isso sugere equivalência prática, mas não houve teste formal de equivalência (TOST). |
| **g de Hedges (em log)** | Diferença padronizada pelo desvio. | 19,4 na escrita e 46,9 na leitura por consulta, muito acima do limiar de 0,8 para "grande", porque a variação dentro de cada condição é minúscula perto da diferença entre os modos. Não é comparável a convenções de ciências humanas: a razão é a medida útil. Na transação única, −0,12 (desprezível, abaixo de 0,2). |
| **P(WAL > DELETE)** | Chance de uma execução WAL superar uma DELETE sorteada. | 1,00 na escrita e na leitura por consulta: toda execução WAL foi mais rápida que toda execução DELETE. 0,500 na transação única, equivalente a um empate. |
| **Wilcoxon por rodada** | O resultado se mantém pareando WAL e DELETE da mesma rodada? | p ≈ 3,9 × 10⁻¹⁸ nas duas cargas principais (o WAL ganhou em todas as 100 rodadas) e 0,70 na transação única. Confirma o resultado e descarta que ele venha de choques entre rodadas. |
| **Spearman (posição e rodada)** | Há deriva ou efeito de ordem? | Posição na rodada: |ρ| ≤ 0,13, sem efeito relevante. Número da rodada: escrita em DELETE 0,23 (fraco), escrita em WAL ≈ 0 e leitura −0,47 (DELETE) e −0,41 (WAL), uma queda moderada. Com n = 100, |ρ| acima de cerca de 0,2 já é significativo. Os dois modos caem juntos entre as rodadas 20 e 50 (F5), então a razão quase não muda. |
| **Mann–Whitney exploratório das latências (Holm por condição)** | A latência difere entre os modos? | Rejeita em todas as latências da escrita e da leitura por consulta. Na transação única, p50, p95 e p99 não diferem (p ajustado = 1). Só o máximo difere (WAL 0,044 ms contra 0,126 ms, p ajustado 2 × 10⁻²⁹), um valor de ordem de 0,1 ms e sujeito ao escalonador do sistema, então é só indício. |

Um cuidado de leitura: os p-valores minúsculos (10⁻³⁴ ou menos) não medem a importância do efeito. O que
sustenta as conclusões são as razões com IC e a separação total das distribuições (F1 e F2).

## 5. Respostas às perguntas do GQM

- **Q1 — o WAL aumenta a vazão de escrita?** Sim: 3,84× (IC 3,76 a 3,91), de 307 para 1.183 transações/s.
- **Q2 — o WAL reduz a latência de cauda das escritas?** Sim. O p95 mediano caiu de 3,49 ms para
  0,95 ms (razão 0,272), o p99 de 3,85 ms para 1,05 ms e o máximo de 9,7 ms para 2,9 ms. A cauda do WAL é
  mais irregular: 7 das 100 execuções têm p95 entre 1,1 e 2,1 ms (F2), ainda abaixo do menor
  p95 do DELETE (3,3 ms). Reportar só a média esconderia isso (Falácia de McNamara).
- **Q3 — o WAL muda o desempenho de leitura, como a documentação diz?** Depende do padrão de transação.
  Com uma transação por consulta, o WAL é 11,2× mais rápido, porque evita as travas de arquivo do DELETE.
  Com as consultas numa só transação, a razão é 0,991× (IC 0,968 a 1,01), sem diferença detectável. Esse IC
  contém tanto 1 quanto a faixa de 0,98 a 0,99 da documentação ("1% a 2% mais lento"), então o estudo não
  refuta a afirmação da documentação nem a confirma: só mostra que, aqui, a diferença não passa de poucos
  por cento.
- **Q4 — o ganho se aproxima dos 4× do Android em ext4?** Na escrita, sim: 3,84× contra "até 4×". O IC não
  inclui 4, mas a referência é um teto relatado em outro sistema de arquivos, e este estudo mede NTFS, então
  a comparação mostra a mesma ordem de grandeza, não um teste da afirmação do Android.

O contraste mais importante é a leitura por consulta: **11,2× no Windows/NTFS** contra 2,65× no piloto
no Mac. A magnitude depende do sistema de arquivos e do SO, e isso limita a generalização (ver #80).

## 6. Figuras

Cada figura tem título, eixos com unidade e legenda. Estão em
[`lab05/data/s02-windows/`](../../lab05/data/s02-windows/).

| Figura | Como ler |
|---|---|
| ![F1](../../lab05/data/s02-windows/f1_vazao.png) | **F1.** Vazão por execução (escala log). Cada ponto é uma execução. Não há sobreposição entre DELETE e WAL, e a escrita no WAL tem execuções lentas isoladas. |
| ![F2](../../lab05/data/s02-windows/f2_ecdf_p95.png) | **F2.** Distribuição acumulada do p95 por execução (escala log). A curva do WAL fica à esquerda (mais rápida) e tem cauda mais longa na escrita. |
| ![F3](../../lab05/data/s02-windows/f3_razao.png) | **F3.** Razão WAL/DELETE com IC de 95% (escala log). A linha 1 marca vazões iguais, a faixa cinza a documentação (0,98 a 0,99) e a linha tracejada os 4× do Android. |
| ![F5](../../lab05/data/s02-windows/f5_deriva.png) | **F5.** Vazão dividida pela mediana de cada condição, por rodada. As quedas das rodadas 9–10, 19–20 e 32 na escrita e a queda da leitura entre as rodadas 20 e 50 atingem os dois modos ao mesmo tempo. |

F4 (poder por tamanho amostral) vem da simulação do planejamento, em [plano-analise.md](plano-analise.md).

## 7. Limites e pendências

- **Ambiente.** Windows/NTFS e SQLite 3.50.4, e não Apple M5/APFS com 3.54.1. A razão da leitura por
  consulta já difere 4× entre o piloto do Mac e esta coleta.
- **Variante `fullfsync=1` ausente.** Só existe no perfil macOS. A resposta sobre durabilidade real
  vem da coleta no Mac (#84): 3,19× ([documento](documento.md), seção 7).
- **Ociosidade e energia não verificadas** durante a coleta (campo `notes` de `environment.json`).
- **Independência.** O bootstrap trata as execuções como independentes, mas as de uma mesma rodada
  compartilham choques (F5). O Wilcoxon por rodada é a verificação, e concorda.
- **Resolução do relógio.** As latências de leitura estão em múltiplos de 0,1 µs, então razões de
  medianas nesse nível (por exemplo a de p50 na transação única, 1,00) têm pouca resolução.
- **Cargas sintéticas, sem concorrência**, num único processo.

## 8. Reprodução

Na raiz do repositório, com Python 3.12 ou superior e `numpy`, `scipy`, `matplotlib`:

```bash
python -m lab05.report lab05/data/s02-windows   # regrava analysis.json e as figuras F1 a F5
python -m lab05.tables lab05/data/s02-windows   # imprime as tabelas da seção 3
python -m pytest lab05/tests -q
```

Quando a coleta do Mac existir (`python -m lab05.reproduce --output-dir lab05/data/s02-macos ...`), os
dois primeiros comandos, apontados para essa pasta, regeneram análise e tabelas, e esta seção de dados e
os textos precisam ser atualizados com os novos números.
