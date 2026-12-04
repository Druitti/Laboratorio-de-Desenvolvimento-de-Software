# Lab05S03 — Impacto para quem usa o SQLite (#80)

Complementa a [análise](analise.md) (#78) e o [documento](documento.md). Os números das tabelas da
seção 3.1 são gerados por `python -m lab05.impact lab05/data/s02-macos` a partir do `analysis.json` da
coleta no ambiente da proposta (Apple M5, SSD/APFS, SQLite 3.54.1, 300 execuções por condição). A coleta no
Windows serve de comparação (seção 4). Fontes acessadas em **03/12/2026**; a revalidação das fontes de
exposição e a checagem do padrão do Core Data foram feitas em **04/12/2026**.

## 1. Resumo

- **Por usuário, o ganho é pequeno; no agregado, depende de premissas.** Com 1.000 confirmações por dia num
  aparelho Apple que usa o journal DELETE, o WAL poupa **0,14 s** de espera de gravação por dia com o
  `fsync` padrão e **8,6 s** se cada confirmação for durável (F_FULLFSYNC). Em 1% dos dispositivos Apple
  (25 milhões), isso soma de cerca de **950 horas por dia** a cerca de **60 mil horas por dia**. A faixa é
  larga porque o custo de uma confirmação depende de o aplicativo pedir ou não a durabilidade real.
- **O valor mede tempo de espera de gravação, não CPU, bateria nem tempo percebido.** Só chega ao usuário
  quando a gravação bloqueia a interface.
- **O ganho só existe onde o SQLite ainda usa DELETE, e nas plataformas Apple e Android boa parte dos
  aplicativos já usa WAL.** O Core Data grava em WAL por padrão desde o iOS 7 e o OS X Mavericks, e o Android
  liga o WAL de compatibilidade por padrão desde a versão 9. O impacto vale para quem usa o SQLite
  diretamente com o padrão DELETE (por exemplo, o módulo `sqlite3` do Python) ou escolheu esse modo.
- **A magnitude não se transfere entre sistemas.** A economia por confirmação foi de 0,136 ms no Mac e de
  2,41 ms no Windows (18× maior), embora a razão WAL/DELETE seja parecida (4,79× e 3,84×).

## 2. Exposição: quem usa o SQLite

| Número | Fonte | O que não garante |
|---|---|---|
| Mais de **1 trilhão** de bancos SQLite em uso, estimados a partir de mais de **4,0 bilhões** de smartphones com centenas de arquivos cada ([sqlite.org, página atualizada em 21/04/2026](https://www.sqlite.org/mostdeployed.html)) | Estimativa dos mantenedores | A própria página diz que números precisos são difíceis de obter. Não diz quantos bancos usam WAL ou DELETE. |
| SQLite presente em todo Android, iPhone, Mac e instalação do Windows 10/11, e nos navegadores Firefox, Chrome e Safari (mesma página) | Lista dos mantenedores | Presença não é uso intenso. |
| Mais de **2,5 bilhões** de dispositivos Apple ativos, informado em 29/01/2026 com os resultados do primeiro trimestre fiscal ([MacRumors](https://www.macrumors.com/2026/01/29/apple-2-5-billion-active-devices/)) | Reportagem que cita o comunicado da Apple (fonte secundária; o comunicado oficial não foi aberto por nós) | Conta todos os dispositivos Apple, não só os que rodam apps com SQLite. |
| Mais de **3 bilhões** de dispositivos Android ativos ([Google I/O de 18/05/2021, via 9to5Google](https://9to5google.com/2021/05/18/android-now-powers-over-3-billion-devices/)) | Anúncio do Google, em reportagem | Em 04/12/2026 não encontramos número oficial mais recente do Google; o de 2021 é um piso. Estimativas de terceiros para 2025 e 2026 vão de cerca de 3,5 a 4,2 bilhões, sem confirmação do Google. |
| **Core Data:** o modo de journal padrão dos repositórios SQLite passou a ser WAL no iOS 7 e no OS X Mavericks; é possível voltar ao DELETE com `NSSQLitePragmasOption` ([Apple QA1809, 29/01/2014](https://developer.apple.com/library/prerelease/ios/qa/qa1809/_index.html); lida em 04/12/2026) | Documentação oficial da Apple | Vale só para quem usa o Core Data. Não verificamos o SwiftData nem as bibliotecas de terceiros (por exemplo, as que chamam a API C do SQLite). Não diz que fração dos aplicativos usa o Core Data. |
| No Android, o WAL de compatibilidade vem ligado por padrão (introduzido no Android 9), e a documentação cita até **4× mais velocidade de escrita em ext4** e desempenho parecido com o DELETE em F2FS ([AOSP](https://source.android.com/docs/core/perf/compatibility-wal)) | Documentação oficial | Com o Room, o modo WAL completo é o padrão; o AOSP permite desligar o WAL de compatibilidade por configuração. |
| A conexão do SQLite usa `journal_mode=DELETE` por padrão, e o WAL é "significativamente mais rápido na maioria dos cenários" ([Write-Ahead Logging](https://www.sqlite.org/wal.html)) | Documentação oficial | Não impõe o WAL: ele não funciona em sistemas de arquivos de rede e exige checkpoints. |

## 3. Do ganho medido ao tempo agregado

**Camada 1 — o que foi medido.** O tempo médio por operação em cada modo, e a economia, vêm da coleta no Mac
(300 execuções por condição, SQLite 3.54.1). A economia é `t_DELETE × (1 − 1/razão)`, e o intervalo usa o IC
de 95% da razão. A escrita durável vem da variante com `fullfsync=1` (500 transações por execução).

**Camada 2 — o que foi suposto.** O número de operações por dispositivo por dia e o de dispositivos que
ainda usam DELETE **não foram medidos**. Os cenários variam as duas premissas em vez de escolher um valor:
de 100 a 10.000 confirmações por dia (e de 1.000 a 100.000 consultas por dia), e dois grupos de
dispositivos (1 milhão e 1% da base Apple). O 1% é uma ilustração, não uma estimativa da fração real em
DELETE; com o Core Data em WAL por padrão, a fração real nos aparelhos Apple pode ser bem menor. Não há
grupo Android: o ganho por operação foi medido em Mac e Windows e não vale para aparelhos Android (outro
hardware e outro sistema de arquivos, e o WAL de compatibilidade já é o padrão). O "IC" das tabelas
reflete **só** a incerteza estatística da razão medida, e é pequeno perto da incerteza das premissas e da
troca de plataforma.

## 3.1 Resultado (Apple M5, APFS, SQLite 3.54.1)

### Ganho por operação (medido)

| Operação | DELETE (ms) | WAL (ms) | Razão | Economia por operação (ms) |
| --- | --- | --- | --- | --- |
| confirmação de escrita (1 INSERT por transação) | 0,172 | 0,0360 | 4,79× | 0,136 (0,136 a 0,137) |
| confirmação de escrita durável (F_FULLFSYNC) | 12,6 | 3,93 | 3,19× | 8,63 (8,58 a 8,67) |
| consulta com sua própria transação | 0,00349 | 0,00129 | 2,71× | 0,00220 (0,00219 a 0,00221) |

### Cenário — confirmação de escrita (1 INSERT por transação) (horas de espera economizadas por dia)

| Cenário (operações por dispositivo por dia) | Por dispositivo (s/dia) | 1 milhão | 1% dos dispositivos Apple |
| --- | --- | --- | --- |
| baixo (100) | 0,014 | 3,8 h (IC 3,8 a 3,8) | 95 h (IC 94 a 95) |
| médio (1.000) | 0,14 | 38 h (IC 38 a 38) | 947 h (IC 943 a 950) |
| alto (10.000) | 1,4 | 379 h (IC 377 a 380) | 9.467 h (IC 9.433 a 9.497) |

### Cenário — confirmação de escrita durável (F_FULLFSYNC) (horas de espera economizadas por dia)

| Cenário (operações por dispositivo por dia) | Por dispositivo (s/dia) | 1 milhão | 1% dos dispositivos Apple |
| --- | --- | --- | --- |
| baixo (100) | 0,86 | 240 h (IC 238 a 241) | 5.990 h (IC 5.960 a 6.018) |
| médio (1.000) | 8,6 | 2.396 h (IC 2.384 a 2.407) | 59.896 h (IC 59.600 a 60.181) |
| alto (10.000) | 86 | 23.959 h (IC 23.840 a 24.072) | 598.963 h (IC 596.003 a 601.807) |

### Cenário — consulta com sua própria transação (horas de espera economizadas por dia)

| Cenário (operações por dispositivo por dia) | Por dispositivo (s/dia) | 1 milhão | 1% dos dispositivos Apple |
| --- | --- | --- | --- |
| baixo (1.000) | 0,0022 | 0,61 h (IC 0,61 a 0,61) | 15 h (IC 15 a 15) |
| médio (10.000) | 0,022 | 6,1 h (IC 6,1 a 6,1) | 153 h (IC 152 a 153) |
| alto (100.000) | 0,22 | 61 h (IC 61 a 61) | 1.527 h (IC 1.522 a 1.532) |

## 4. Comparação com o Windows

A coleta em Windows/NTFS (SQLite 3.50.4, 100 execuções por condição, `lab05/data/s02-windows`) dá uma razão
parecida na escrita e muito diferente na leitura por consulta. A economia por operação é bem maior no Windows
porque a confirmação em DELETE custa mais tempo absoluto.

| Operação | Mac: DELETE → WAL (razão) | Mac: economia | Windows: DELETE → WAL (razão) | Windows: economia |
|---|---|---|---|---|
| Confirmação de escrita, `fsync` padrão | 0,172 → 0,036 ms (4,79×) | 0,136 ms | 3,25 → 0,848 ms (3,84×) | 2,41 ms |
| Consulta com sua própria transação | 3,49 → 1,29 µs (2,71×) | 2,2 µs | 41,7 → 3,72 µs (11,2×) | 38 µs |

Com 1.000 confirmações por dia e 25 milhões de aparelhos, o Windows daria 16.713 h por dia contra 947 h no
Mac. Esse é o contraste que importa: **usar a medição de um sistema de arquivos para estimar outro erra por
uma ordem de grandeza**, mesmo quando a razão WAL/DELETE parece estável. Os números do Windows não servem para
estimar o impacto em aparelhos Apple.

## 5. O que isso significa para quem usa o SQLite

- **Desenvolvedores que embarcam o SQLite com o padrão DELETE.** No Mac, cada confirmação custou 0,172 ms em
  DELETE e 0,036 ms em WAL, e 12,6 ms contra 3,9 ms quando a durabilidade é real. Aplicativos que gravam
  muito (por exemplo, uma confirmação por evento), que pedem durabilidade real ou que gravam na thread da
  interface são os que mais ganham. A mudança é uma linha (`PRAGMA journal_mode=WAL`), com os custos da
  documentação oficial: arquivos `-wal` e `-shm`, checkpoints e nenhuma garantia em sistemas de arquivos de
  rede. Quem usa o Core Data já está em WAL e não tem esse ganho a buscar.
- **Quem faz muitas consultas pequenas.** Com uma transação por consulta, o WAL poupou 2,2 µs por consulta no
  Mac. Agrupar as consultas numa transação elimina a diferença (1,01× na transação única, IC 0,971 a 1,06),
  então a mudança de modo e o agrupamento resolvem o mesmo problema e não se somam sempre.
- **Empresas com muitos dispositivos ou instâncias.** O ganho aparece como menos tempo de espera de gravação
  por operação, e vale ser medido nos próprios aplicativos, no próprio sistema de arquivos, antes de supor
  qualquer economia.
- **Usuários finais.** O efeito é indireto e pequeno por pessoa (de décimos de segundo a poucos segundos por
  dia nos cenários). Só se torna perceptível quando uma gravação bloqueia a tela ou quando o aparelho faz
  muitas gravações duráveis.

## 6. O que não é possível afirmar

1. **Não medimos nenhum dispositivo móvel.** A coleta principal é um Mac com Apple M5 e APFS, e a de
   comparação é Windows 11 com NTFS. iPhone e Android usam outro hardware e outros sistemas de arquivos
   (APFS em outra pilha de armazenamento, ext4 e F2FS). O AOSP relata ganho de até 4× em ext4 e desempenho
   parecido em F2FS, então o resultado do Mac não vale como estimativa para eles.
2. **Não sabemos quantos dispositivos usam DELETE.** O número de bancos e de dispositivos mede exposição, não
   adoção do modo. Sabemos que o Core Data (iOS 7 em diante) e o WAL de compatibilidade do Android (Android 9
   em diante) usam WAL por padrão, mas não sabemos que fração dos aplicativos usa essas camadas, nem o que
   fazem o SwiftData e as bibliotecas de terceiros. Os cenários de 1% são ilustrativos.
3. **Não sabemos quantas operações cada dispositivo faz por dia**, nem que parte delas bloqueia o usuário nem
   que parte pede durabilidade real. O número de operações é premissa.
4. **Tempo de gravação não é CPU, energia nem experiência do usuário.** A economia é tempo de espera da
   chamada de confirmação (em geral I/O), somado entre dispositivos, e não horas de processamento.
5. **O estudo usa cargas sintéticas, sem concorrência**, com uma linha de 100 bytes por transação, num único
   processo e pelo módulo `sqlite3` do Python. Transações grandes, leitores e escritores simultâneos e
   checkpoints longos não foram medidos.
6. **A durabilidade real só foi medida no Mac** (`fullfsync=1`, 500 transações por execução, 3,19×). O
   `fsync` do Windows não está validado como durabilidade real, e `fullfsync=1` não existe lá.
7. **A versão 3.54.1 do Mac é posterior à 3.51.3**, que corrigiu um *WAL-reset bug* que a documentação
   considera improvável em uso comum. A coleta do Windows (3.50.4) é anterior à correção, e o estudo não
   investigou o efeito disso.
8. **Os números de exposição são estimativas** (a do SQLite é dos mantenedores; a da Apple vem de reportagem; a
   do Android é de 2021 e não achamos número oficial mais recente).

O que o estudo sustenta é o contrário: num ambiente controlado, o modo de journal **causa** a diferença
medida, com razões de 4,79× na escrita, 3,19× na escrita durável e 2,71× na leitura por consulta no Mac, e sem
diferença na transação única. O que ele não sustenta é quanto tempo as pessoas de fato economizam.

## 7. Como atualizar

Se houver nova coleta, rodar `python -m lab05.report <pasta>` e `python -m lab05.impact <pasta>` e trocar as
tabelas da seção 3.1. A comparação entre plataformas (seção 4) continua sendo a melhor evidência disponível
para medir o limite da generalização do item 1 da seção 6.
