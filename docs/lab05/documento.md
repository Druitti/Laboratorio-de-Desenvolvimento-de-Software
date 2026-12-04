# Lab05 — WAL × rollback no SQLite em operação

Documento final do grupo (#81, atualizado com a coleta no ambiente da proposta em #84). Proposta:
[proposta.md](proposta.md) (#74). Ameaças e decisões de medição: [ameacas-medicao.md](ameacas-medicao.md)
(#79). Análise da coleta no Windows: [analise.md](analise.md) (#78). Impacto: [impacto.md](impacto.md) (#80).

> **Estado dos números.** A seção 7 traz duas coletas completas: a do ambiente da proposta (Apple M5,
> SSD/APFS, SQLite 3.54.1, 300 execuções por condição, `lab05/data/s02-macos/`, #84) e a replicação em
> Windows/NTFS (SQLite 3.50.4, 100 por condição, `lab05/data/s02-windows/`, #77 e #78). O piloto e as
> verificações de validade aparecem só para comparação.

## Resumo

O SQLite é o banco de dados mais usado do mundo, presente em todo celular, Mac e navegador.
Comparamos os dois modos de journal da versão atual (3.54.1), DELETE (o padrão) e WAL, num
computador Apple com SSD e APFS, e replicamos a coleta em Windows com NTFS. Nas escritas, o WAL foi
4,79× mais rápido no Mac com o `fsync` padrão, 3,19× com a durabilidade real (F_FULLFSYNC) e 3,84× no
Windows. Nas leituras, a vantagem depende do padrão de uso: quando cada consulta abre sua própria
transação, o WAL foi 2,71× mais rápido no Mac e 11,2× no Windows; quando as consultas compartilham uma
transação, não houve diferença detectável nos dois ambientes. O sentido do efeito se manteve nos dois
sistemas, mas a magnitude mudou com o SO e o sistema de arquivos.

Para quem usa o SQLite, o ganho por confirmação no Mac é pequeno (0,136 ms com o `fsync` padrão e
cerca de 8,6 ms com durabilidade real), e só existe onde o aplicativo ainda usa o modo DELETE: o Core
Data e o WAL de compatibilidade do Android já usam WAL por padrão. Em 1% dos dispositivos Apple, a
economia seria de cerca de 950 a 60 mil horas de espera por dia, um cenário ilustrativo, e não uma
previsão. Nenhum celular foi medido, e os números do Windows dão uma economia 18× maior por confirmação,
então a medição de um sistema de arquivos não vale para outro.

## 1. O software e os três critérios

| Critério | Evidência (acesso em 26/11/2026) |
|---|---|
| Real | Biblioteca de domínio público com documentação oficial ([sqlite.org](https://www.sqlite.org/index.html)). |
| Em operação | Versão 3.54.1 de 16/10/2026; linhas 3.53, 3.50 e 3.44 corrigidas em 13/11/2026 ([histórico](https://www.sqlite.org/chronology.html)). |
| Alto impacto | Todo Android, iPhone, Mac, Windows 10/11 e os navegadores Firefox, Chrome e Safari; mais de 1 trilhão de bancos em uso, segundo os mantenedores ([most deployed](https://www.sqlite.org/mostdeployed.html)). |
| Configuração em produção | WAL é o padrão dos aplicativos Android desde a versão 9 ([AOSP](https://source.android.com/docs/core/perf/compatibility-wal)) e do Core Data da Apple desde o iOS 7 ([QA1809](https://developer.apple.com/library/prerelease/ios/qa/qa1809/_index.html), lida em 04/12/2026). |

O objeto de pesquisa é a biblioteca em funcionamento, rodando localmente. O estudo não minera
nem analisa o repositório, como exige o enunciado.

## 2. Pergunta e caminho

> No SQLite 3.54.1, num computador Apple com SSD e APFS, o modo de journal WAL muda a vazão e a
> latência de escritas e de leituras em relação ao journal de rollback padrão (DELETE)?

O caminho combina um experimento controlado, rodando o software no ambiente do grupo, com
análise documental: os resultados são comparados com as afirmações publicadas pelos
mantenedores (WAL "significativamente mais rápido", mas 1% a 2% mais lento em leituras) e pelo
Android (4× na escrita em ext4). A coleta em Windows/NTFS não estava na proposta; ela entra como
replicação em outro SO e outro sistema de arquivos.

## 3. Método

- **Fatores:** `journal_mode` {DELETE, WAL} × carga {escrita, leitura}; variantes de sensibilidade:
  leitura em transação única e, só no macOS, escrita com `fullfsync=1`.
- **Métricas (GQM):** vazão em operações/s; latências p50, p95, p99 e máxima. Todas em escala de
  razão.
- **Hipóteses:** H0 de distribuições iguais entre WAL e DELETE, por carga; testes bilaterais a 5%
  com Welch × Mann–Whitney e correção de Holm por família (principal e sensibilidade).
- **Controle:** banco novo por execução, ordem das condições sorteada em cada rodada, 2 rodadas de
  aquecimento descartadas, `synchronous=FULL` e as demais configurações fixas, ambiente registrado em JSON.
- **Tamanho amostral:** começa em 100 execuções por condição e é reestimado na rodada 30, sem olhar o
  efeito, com teto de 300 ([plano de análise](plano-analise.md)). No Mac, a leitura em transação única
  variou tanto que a meta de poder não foi atingida na grade, e a coleta foi até o teto de 300.

## 4. As 7 categorias da pesquisa (revisadas)

| Categoria | Classificação | Justificativa | Mudança desde a S01 |
|---|---|---|---|
| Natureza | Aplicada | Orienta a escolha do `journal_mode` por quem embarca o SQLite. | Nenhuma |
| Objetivos | Explicativa | O modo de journal é manipulado para testar se ele causa a diferença de desempenho. | As verificações explicaram também o mecanismo: a diferença nas leituras vem do custo de abrir transações. |
| Abordagem | Quantitativa | Métricas em escala de razão, estatística descritiva, testes e tamanho do efeito. | Nenhuma |
| Procedimentos | Experimental, com replicação e apoio documental | Experimento controlado em laboratório, repetido em dois ambientes; os resultados são confrontados com as afirmações oficiais. | Entrou a replicação em Windows/NTFS. |
| Tempo | Transversal | Medições em sessões curtas, uma versão por ambiente. | Nenhuma |
| Controle | Experimento controlado | Fator manipulado, demais configurações fixas, ordem sorteada, aquecimento descartado e repetição. | O aquecimento descartado eliminou a deriva vista no piloto (ρ de 0,70 para no máximo 0,21 no Mac). |
| Nível de evidência | Alto para a validade interna; moderado para a generalização do sentido do efeito; baixo para a da magnitude | Manipulação, aleatorização e repetição sustentam a causalidade em cada máquina. Dois SO e dois sistemas de arquivos concordam no sentido, mas a magnitude da leitura variou 4×. | A replicação permitiu separar o que generaliza (o sentido) do que não generaliza (a magnitude). |

## 5. Conceitos da disciplina aplicados

| Conceito | Onde aparece |
|---|---|
| GQM | Objetivo no template de Basili, 4 perguntas e 5 métricas ([proposta](proposta.md), seção 3) |
| Entidades e atributos | Produto (biblioteca); atributo externo (desempenho); medidas diretas e derivadas |
| Escalas | Vazão e latências em escala de razão; fatores nominais; ordem ordinal ([ameaças](ameacas-medicao.md), seção 1) |
| Goodhart, Campbell, McNamara | `synchronous` fixo, durabilidade medida, cauda reportada, custos do WAL citados |
| Planejamento de experimentos | Hipóteses, variáveis, controle, aleatorização, repetição e n por simulação de poder |
| Ameaças à validade | Os 4 tipos, com evidência medida, mitigação e conformidade das coletas |
| Análise | Welch × Mann–Whitney, Holm, razão das médias geométricas com IC, poder, reaproveitados do Lab04 |

## 6. O que veio dos laboratórios anteriores

| Laboratório | Reaproveitamento | O que é novo |
|---|---|---|
| Lab01 | Kanban no GitHub Projects, issues por integrante e sprint | — |
| Lab02 | Tratamentos e ordem aleatória das condições | Objeto é um software em operação, não pessoas |
| Lab03 | Não reaproveitado: as métricas DORA medem entrega e operação ao longo do tempo, e este estudo é um experimento de desempenho em sessões curtas | — |
| Lab04 | Escolha do par Welch × Mann–Whitney e simulação de poder para definir o n; o código do Lab05 importa `lab04.robustness` e `lab04.power` (`lab05/power.py`) | Dados vêm de um experimento controlado, e não de observação; poder simulado com a dispersão medida nas execuções |

## 7. Resultados

### Ambiente da proposta: Apple M5, SSD/APFS, SQLite 3.54.1 (n = 300 por condição)

Tabelas geradas por `python -m lab05.tables lab05/data/s02-macos`. A razão é entre as médias geométricas,
com IC de 95% por bootstrap.

| Carga | DELETE (média) | WAL (média) | WAL/DELETE (IC 95%) | Teste primário | p ajustado (Holm) | Rejeita H0 |
|---|---:|---:|---:|---|---:|---|
| Escrita | 5.803 transações/s | 27.827 transações/s | 4,79× (4,72 a 4,85) | Welch (log) | < 10⁻³⁰⁰ (principal) | sim |
| Leitura, 1 transação por consulta | 286.728 consultas/s | 775.916 consultas/s | 2,71× (2,69 a 2,72) | Mann–Whitney | 1,1 × 10⁻⁹⁹ (principal) | sim |
| Escrita com F_FULLFSYNC | 79,6 transações/s | 254 transações/s | 3,19× (3,16 a 3,23) | Mann–Whitney | 2,1 × 10⁻⁹⁹ (sensibilidade) | sim |
| Leitura, transação única | 1.133.545 consultas/s | 1.148.001 consultas/s | 1,01× (0,971 a 1,06) | Mann–Whitney | 0,23 (sensibilidade) | não |

Nas cargas em que H0 foi rejeitada, toda execução WAL foi mais rápida que toda execução DELETE
(P(WAL > DELETE) = 1,00). A latência p95 mediana das escritas caiu de 0,234 ms para 0,047 ms com o
`fsync` padrão e de 13,6 ms para 4,21 ms com F_FULLFSYNC. A correlação entre vazão e rodada ficou em
|ρ| ≤ 0,21 em todas as condições. Os p-valores minúsculos não medem a importância do efeito: quem
mede é a razão com o IC.

### Replicação: Windows 11, SSD NVMe/NTFS, SQLite 3.50.4 (n = 100 por condição)

| Carga | DELETE | WAL | WAL/DELETE (IC 95%) | p ajustado (Holm) |
|---|---:|---:|---:|---:|
| Escrita | 307 transações/s | 1.183 transações/s | 3,84× (3,76 a 3,91) | 6 × 10⁻¹⁵⁸ |
| Leitura, 1 transação por consulta | 23.981 consultas/s | 268.660 consultas/s | 11,2× (11,1 a 11,4) | 2,6 × 10⁻³⁴ |
| Leitura, transação única | 961.576 consultas/s | 954.462 consultas/s | 0,991× (0,968 a 1,01) | 0,99 (sensibilidade) |

Detalhes em [analise.md](analise.md).

### Coerência com o piloto e as verificações (Mac, 10 execuções)

| Carga | Piloto ou verificação | Coleta completa no Mac |
|---|---:|---:|
| Escrita, `fsync` padrão | 4,52× | 4,79× |
| Escrita, F_FULLFSYNC | 3,07× | 3,19× |
| Leitura, 1 transação por consulta | 2,64× | 2,71× |
| Leitura, transação única | 1,08× | 1,01× |

As estimativas preliminares ficaram a no máximo 7% das finais, o que mostra que o desenho já era
estável com poucas execuções.

### Figuras

Todas com título, eixos com unidade e legenda, geradas por `python -m lab05.report <pasta>`.

![F3 — Razão WAL/DELETE no Mac, com IC de 95%](../../lab05/data/s02-macos/f3_razao.png)

**F3 (Mac).** Razão WAL/DELETE em escala log. A linha em 1 marca vazões iguais, a faixa cinza a documentação
(0,98 a 0,99) e a linha tracejada os 4× do Android. O IC da transação única contém 1 e a faixa da
documentação.

![F1 — Vazão por execução no Mac](../../lab05/data/s02-macos/f1_vazao.png)

**F1 (Mac).** Vazão de cada execução (escala log). Nas duas cargas principais, escrita e leitura por
consulta, as distribuições dos dois modos não se sobrepõem.

![F2 — Distribuição acumulada do p95 no Mac](../../lab05/data/s02-macos/f2_ecdf_p95.png)

**F2 (Mac).** Distribuição acumulada da latência p95 por execução. Mostra a cauda das latências, que a média
esconderia (Falácia de McNamara).

![F3 — Razão WAL/DELETE no Windows, com IC de 95%](../../lab05/data/s02-windows/f3_razao.png)

**F3 (Windows).** A mesma figura na replicação. O sentido do efeito se repete, e a magnitude da leitura por
consulta é 4× maior.

![F5 — Deriva da vazão por rodada no Mac](../../lab05/data/s02-macos/f5_deriva.png)

**F5 (Mac).** Vazão dividida pela mediana de cada condição, por rodada. Não há tendência ao longo das 300
rodadas (|ρ| ≤ 0,21 com o número da rodada). As quedas são isoladas, e várias coincidem nos dois modos na
mesma rodada, o que aponta para choques do sistema e não para efeito do modo de journal.

![F4 — Poder por tamanho amostral](../../lab05/data/s02-macos/f4_poder.png)

**F4.** Poder por tamanho amostral, da simulação do planejamento ([plano de análise](plano-analise.md)).
Justifica começar em 100 execuções por condição.

## 8. Ameaças à validade (resumo)

- **Conclusão:** n de 300 (Mac) e 100 (Windows) por condição; Holm por família; Welch e Mann–Whitney
  concordam em todas as cargas.
- **Interna:** a deriva do piloto (ρ = 0,70) não reapareceu no Mac depois do aquecimento descartado
  (|ρ| ≤ 0,21). No Windows, as leituras caíram juntas nos dois modos entre as rodadas 20 e 50, sem mudar
  a razão. Na coleta do Mac, o app do Claude e um processo de máquina virtual do sistema ficaram abertos
  (carga média de 1,8 antes da coleta), e o horário de cada execução não foi registrado em nenhuma das
  duas coletas; a ordem das rodadas cobre a verificação de deriva.
- **Construto:** a sobrecarga do Python (cerca de 1 µs por chamada) torna a razão das leituras um limite
  inferior; leituras com uma transação por consulta medem travas; o `fsync` padrão do macOS não garante
  durabilidade, por isso F_FULLFSYNC foi medido.
- **Externa:** dois computadores de mesa, binding Python e cargas sintéticas; nenhum celular foi medido.
  A coleta no Windows usou SQLite 3.50.4, não a versão da proposta, e não teve energia nem ociosidade
  verificadas.

Detalhes, evidências e a conformidade das duas coletas com o protocolo em
[ameacas-medicao.md](ameacas-medicao.md).

## 9. O que o estudo mostrou

Respostas às perguntas do GQM no ambiente da proposta (Mac):

1. **Q1 — O WAL aumenta a vazão de escrita no APFS?** Sim: 4,79× (IC 4,72 a 4,85). No Windows, 3,84×.
2. **Q2 — O WAL reduz a latência de cauda das escritas?** Sim: o p95 mediano caiu para cerca de um quinto
   (0,234 para 0,047 ms) e, com durabilidade real, para menos de um terço (13,6 para 4,21 ms).
3. **Q3 — O WAL muda o desempenho de leitura, como diz a documentação?** Depende do padrão de transação.
   Com uma transação por consulta, o WAL foi 2,71× mais rápido no Mac e 11,2× no Windows, porque evita as
   travas de arquivo do DELETE. Com as consultas numa transação, a razão foi 1,01× no Mac (IC 0,971 a 1,06)
   e 0,991× no Windows. Os dois IC contêm 1 e a faixa de 0,98 a 0,99 da documentação ("1% a 2% mais
   lento"), então o estudo não confirma nem refuta essa afirmação: só mostra que, aqui, a diferença não
   passa de poucos por cento.
4. **Q4 — O ganho no APFS se aproxima dos 4× do Android em ext4?** Sim, na mesma ordem e um pouco acima:
   4,79×, com IC que não inclui 4. Como a referência é um "até 4×" relatado em outro sistema de arquivos,
   isso compara ordens de grandeza, não testa a afirmação do Android.
5. **A vantagem resiste à durabilidade real:** com F_FULLFSYNC, a vazão absoluta cai cerca de 70× no
   DELETE e 110× no WAL, mas o WAL continua 3,19× mais rápido.
6. **O sentido generaliza; a magnitude não:** nos dois SO, o WAL nunca foi mais lento, mas a vantagem nas
   leituras por consulta foi 4× maior no Windows. A vazão absoluta das escritas no Windows (307
   transações/s) ficou mais perto da do Mac com F_FULLFSYNC (80) do que da do Mac com o `fsync` padrão
   (5.803), o que sugere que a sincronização padrão do Windows é mais custosa; o estudo não validou se ela
   garante durabilidade.

## 10. O que isso significa para quem usa o SQLite

- **Desenvolvedores que embarcam o SQLite com o padrão DELETE:** ativar o WAL é uma decisão de uma linha
  (`PRAGMA journal_mode=WAL`) que multiplica a vazão de escrita por 3 a 5 nos ambientes medidos e mantém
  a vantagem quando a durabilidade é levada a sério.
- **Aplicativos que fazem muitas consultas pequenas:** agrupar as consultas numa transação e trocar de
  modo de journal resolvem o mesmo custo (as travas por transação), então depois do agrupamento o WAL
  quase não acrescenta (1,01× no Mac e 0,991× no Windows).
- **Tempo de espera por confirmação:** no Mac, o WAL poupou 0,136 ms por confirmação com o `fsync` padrão
  e cerca de 8,6 ms por confirmação durável (12,6 ms contra 3,9 ms); no Windows, 2,41 ms. Com 1.000
  confirmações por dia, isso dá de 0,14 s a 8,6 s por aparelho. O ganho por pessoa é pequeno, e o
  agregado depende de premissas sobre quantos aparelhos ainda usam DELETE: em 1% dos dispositivos Apple
  (25 milhões), de cerca de 950 a 60 mil horas de espera por dia. Como o Core Data usa WAL por padrão desde
  o iOS 7 e o Android liga o WAL de compatibilidade desde a versão 9, o ganho vale para quem usa o SQLite
  diretamente com DELETE. Os cenários, as fontes e os limites estão em [impacto.md](impacto.md) (#80),
  calculados com os dados do Mac. Os do Windows dariam 18× mais por confirmação (2,41 ms), o que mostra que
  a economia não se transfere entre sistemas de arquivos.
- **Custos a considerar:** o WAL não funciona em sistemas de arquivos de rede, cria os arquivos
  -wal e -shm e exige checkpoints, segundo a documentação oficial.

## 11. Limitações e o que não é possível afirmar

- Os resultados valem para um Apple M5 com APFS e SQLite 3.54.1 e para um computador AMD com Windows,
  NTFS e SQLite 3.50.4, acessados pelo Python. Não é possível afirmar a mesma magnitude em iPhones, que
  também usam APFS mas outro hardware e outra pilha de armazenamento, nem em Android, onde o próprio
  projeto relata ganho de 4× em ext4 e quase nenhum em F2FS.
- A coleta no Windows não seguiu toda a proposta: usou a versão 3.50.4, anterior à correção do *WAL-reset
  bug* da 3.51.3, e não verificou energia nem ociosidade. Ela vale como replicação, não como substituta
  da coleta no ambiente proposto.
- As cargas são sintéticas, com uma linha de 100 bytes por operação, num único processo; transações
  grandes, concorrência entre leitores e escritores e checkpoints longos não foram medidos.
- O estudo mostra que o modo de journal causa a diferença em cada máquina, não quanto tempo os usuários
  de fato economizam; isso depende do padrão de uso de cada aplicativo.

## 12. Reprodução

Na raiz do repositório, com Python 3.12 ou superior e `numpy`, `scipy` e `matplotlib`:

```bash
python -m lab05.report lab05/data/s02-macos   # reanalisa as medições versionadas do Mac
python -m lab05.tables lab05/data/s02-macos   # tabelas da seção 7
python -m lab05.impact lab05/data/s02-macos   # tempo economizado por operação no Mac
```

Para uma nova coleta no ambiente da proposta (macOS arm64 com SQLite 3.54.1), use uma pasta nova:
`python -m lab05.reproduce --output-dir <pasta> --storage "..." --notes "..."`. Detalhes e protocolo no
[README do lab05](../../lab05/README.md).
