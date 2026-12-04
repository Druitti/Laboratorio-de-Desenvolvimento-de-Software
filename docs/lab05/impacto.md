# Lab05S03 — Impacto para quem usa o SQLite (#80)

Complementa a [análise](analise.md) (#78) e o [documento](documento.md). Os números das tabelas da
seção 3 são gerados por `python -m lab05.impact lab05/data/s02-windows` a partir do `analysis.json`.
Todas as fontes foram acessadas em **03/12/2026**.

## 1. Resumo

- **Por usuário, o ganho é pequeno; no agregado, é grande.** Com 1.000 confirmações por dia num
  aparelho que usa o journal DELETE, o WAL poupa cerca de 2,4 segundos de espera de gravação por dia
  (medido em Windows/NTFS). Em 1% dos dispositivos Apple (25 milhões), isso soma mais de 16 mil horas por dia.
- **O valor mede tempo de espera de gravação, não CPU, bateria nem tempo percebido.** Só chega ao usuário
  quando a gravação bloqueia a interface.
- **O ganho só existe onde o SQLite ainda usa DELETE.** No Android, o WAL de compatibilidade já vem
  ligado por padrão, então o impacto vale para quem não usa essa configuração (por exemplo, o módulo
  `sqlite3` do Python, cuja conexão segue o padrão DELETE).
- **A magnitude não se transfere entre sistemas.** A leitura por consulta foi 11,2× mais rápida no
  Windows/NTFS e 2,6× no piloto no Mac. Os valores abaixo são do Windows.

## 2. Exposição: quem usa o SQLite

| Número | Fonte | O que não garante |
|---|---|---|
| Mais de **1 trilhão** de bancos SQLite em uso, estimados a partir de mais de **4,0 bilhões** de smartphones com centenas de arquivos cada ([sqlite.org, página atualizada em 21/04/2026](https://www.sqlite.org/mostdeployed.html)) | Estimativa dos mantenedores | A própria página diz que números precisos são difíceis de obter. Não diz quantos bancos usam WAL ou DELETE. |
| SQLite presente em todo Android, iPhone, Mac e instalação do Windows 10/11, e nos navegadores Firefox, Chrome e Safari (mesma página) | Lista dos mantenedores | Presença não é uso intenso. |
| Mais de **2,5 bilhões** de dispositivos Apple ativos, informado em 29/01/2026 ([MacRumors](https://www.macrumors.com/2026/01/29/apple-2-5-billion-active-devices/)) | Reportagem sobre a divulgação de resultados da Apple (fonte secundária; o comunicado oficial não foi aberto) | Conta todos os dispositivos Apple, não só os que rodam apps com SQLite. |
| Mais de **3 bilhões** de dispositivos Android ativos ([Google I/O de 18/05/2021, via 9to5Google](https://9to5google.com/2021/05/18/android-now-powers-over-3-billion-devices/)) | Anúncio do Google, em reportagem | Dado de 2021, então é um piso. Fontes de terceiros citam cerca de 3,9 bilhões em 2026, sem confirmação do Google. |
| No Android, o WAL de compatibilidade vem ligado por padrão (introduzido no Android 9), e a documentação cita até **4× mais velocidade de escrita em ext4** e desempenho parecido com o DELETE em F2FS ([AOSP](https://source.android.com/docs/core/perf/compatibility-wal)) | Documentação oficial | Com o Room, o modo WAL completo é o padrão; o AOSP permite desligar o WAL de compatibilidade por configuração. |
| A conexão do SQLite usa `journal_mode=DELETE` por padrão, e o WAL é "significativamente mais rápido na maioria dos cenários" ([Write-Ahead Logging](https://www.sqlite.org/wal.html)) | Documentação oficial | Não impõe o WAL: ele não funciona em sistemas de arquivos de rede e exige checkpoints. |

## 3. Do ganho medido ao tempo agregado

**Camada 1 — o que foi medido.** O tempo médio por operação em cada modo, e a economia, vêm da coleta
(100 execuções por condição, Windows/NTFS, SQLite 3.50.4). A economia é `t_DELETE × (1 − 1/razão)`, e o
intervalo usa o IC de 95% da razão.

**Camada 2 — o que foi suposto.** O número de operações por dispositivo por dia e o de dispositivos que
ainda usam DELETE **não foram medidos**. Os cenários variam as duas premissas em vez de escolher um valor:
operações de 100 a 10.000 confirmações por dia (e de 1.000 a 100.000 consultas por dia), e três grupos de
dispositivos (1 milhão, 1% da base Apple e 1% da base Android). Os 1% são ilustrações, não estimativas da
fração real em DELETE. O "IC" das tabelas reflete **só** a incerteza estatística da razão medida, e é
pequeno perto da incerteza das premissas e da troca de plataforma.

## 3.1 Resultado

### Ganho por operação (medido)

| Operação | DELETE (ms) | WAL (ms) | Razão | Economia por operação (ms) |
| --- | --- | --- | --- | --- |
| confirmação de escrita (1 INSERT por transação) | 3,25 | 0,848 | 3,84× | 2,41 (2,39 a 2,42) |
| consulta com sua própria transação | 0,0417 | 0,00372 | 11,2× | 0,0380 (0,0379 a 0,0380) |

### Cenário — confirmação de escrita (1 INSERT por transação) (horas de espera economizadas por dia)

| Cenário (operações por dispositivo por dia) | Por dispositivo (s/dia) | 1 milhão | 1% dos dispositivos Apple | 1% dos dispositivos Android |
| --- | --- | --- | --- | --- |
| baixo (100) | 0,24 | 67 h (IC 66 a 67) | 1.671 h (IC 1.659 a 1.682) | 2.006 h (IC 1.991 a 2.018) |
| médio (1.000) | 2,4 | 669 h (IC 664 a 673) | 16.713 h (IC 16.595 a 16.820) | 20.056 h (IC 19.914 a 20.184) |
| alto (10.000) | 24 | 6.685 h (IC 6.638 a 6.728) | 167.133 h (IC 165.949 a 168.199) | 200.560 h (IC 199.139 a 201.839) |

### Cenário — consulta com sua própria transação (horas de espera economizadas por dia)

| Cenário (operações por dispositivo por dia) | Por dispositivo (s/dia) | 1 milhão | 1% dos dispositivos Apple | 1% dos dispositivos Android |
| --- | --- | --- | --- | --- |
| baixo (1.000) | 0,038 | 11 h (IC 11 a 11) | 264 h (IC 263 a 264) | 316 h (IC 316 a 317) |
| médio (10.000) | 0,38 | 105 h (IC 105 a 106) | 2.637 h (IC 2.634 a 2.641) | 3.165 h (IC 3.161 a 3.169) |
| alto (100.000) | 3,8 | 1.055 h (IC 1.054 a 1.056) | 26.374 h (IC 26.338 a 26.410) | 31.649 h (IC 31.605 a 31.692) |

## 4. O que isso significa para quem usa o SQLite

- **Desenvolvedores que embarcam o SQLite com o padrão DELETE.** Cada confirmação de escrita custou
  3,25 ms em DELETE e 0,85 ms em WAL. Aplicativos que gravam muito (por exemplo, uma confirmação por
  evento) ou que gravam na thread da interface são os que mais ganham. A mudança é uma linha
  (`PRAGMA journal_mode=WAL`), com os custos da documentação oficial: arquivos `-wal` e `-shm`,
  checkpoints e nenhuma garantia em sistemas de arquivos de rede.
- **Quem faz muitas consultas pequenas.** Com uma transação por consulta, o WAL poupou 38 µs por consulta.
  Agrupar as consultas numa transação elimina a diferença (0,991× na transação única), então a mudança de
  modo e o agrupamento resolvem o mesmo problema e não se somam sempre.
- **Empresas com muitos dispositivos ou instâncias.** O ganho aparece como menos tempo de espera de
  gravação por operação, e vale ser medido nos próprios aplicativos antes de supor qualquer economia.
- **Usuários finais.** O efeito é indireto e pequeno por pessoa (segundos por dia nos cenários). Só se
  torna perceptível quando uma gravação bloqueia a tela ou quando o aparelho faz muitas gravações.

## 5. O que não é possível afirmar

1. **Não medimos nenhum dispositivo móvel.** A coleta é Windows 11 com NTFS e SQLite 3.50.4. Os
   dispositivos que dão escala ao impacto (iPhone, Mac e Android) usam outro hardware e outros sistemas
   de arquivos (APFS, ext4 e F2FS). A leitura por consulta foi 11,2× no Windows e 2,6× no piloto no Mac, e
   o próprio AOSP relata ganho de 4× em ext4 e desempenho parecido em F2FS, então o ganho de 3,84× não
   vale como estimativa para eles.
2. **Não sabemos quantos dispositivos usam DELETE.** O número de bancos e de dispositivos mede
   exposição, não adoção do modo. No Android o WAL de compatibilidade já é o padrão, e não verificamos o
   padrão das bibliotecas da Apple. Os cenários de 1% são ilustrativos.
3. **Não sabemos quantas operações cada dispositivo faz por dia**, nem que parte delas bloqueia o usuário.
   O número de operações é premissa.
4. **Tempo de gravação não é CPU, energia nem experiência do usuário.** A economia é tempo de espera da
   chamada de confirmação (em geral I/O), somado entre dispositivos, e não horas de processamento.
5. **O estudo usa cargas sintéticas, sem concorrência**, com uma linha de 100 bytes por transação, num
   único processo e pelo módulo `sqlite3` do Python. Transações grandes, leitores e escritores
   simultâneos e checkpoints longos não foram medidos.
6. **O `fsync` do Windows não está validado como durabilidade real**, e a variante `fullfsync=1`, que
   só existe no macOS, ainda não foi coletada.
7. **A versão medida (3.50.4) é anterior à 3.51.3**, que corrigiu um *WAL-reset bug* que a
   documentação considera improvável em uso comum. O estudo não investigou o efeito disso.
8. **Os números de exposição são estimativas** (a do SQLite é dos mantenedores; a da Apple vem de
   reportagem; a do Android é de 2021).

O que o estudo sustenta é o contrário: num ambiente controlado, o modo de journal **causa** a diferença
medida, com razões de 3,84× na escrita e 11,2× na leitura por consulta e sem diferença na transação
única. O que ele não sustenta é quanto tempo as pessoas de fato economizam.

## 6. Atualização com a coleta no Mac

> A pasta `lab05/data/s02-macos` existe desde #84. No Mac, o WAL poupou 0,136 ms por confirmação com
> o `fsync` padrão e cerca de 8,6 ms por confirmação durável ([documento](documento.md), seção 10).
> A troca das tabelas deste documento segue o roteiro abaixo.

Quando existir `lab05/data/s02-macos`, rodar `python -m lab05.report` e
`python -m lab05.impact lab05/data/s02-macos` nessa pasta, e trocar os números e o ambiente
deste documento. A comparação entre as duas plataformas é a melhor evidência disponível para
medir o limite da generalização do item 1 da seção 5.
