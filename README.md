# Enlace QPSK com códigos polares (HackRF → RTL-SDR)

Enlace QPSK com codificação polar feito em GNU Radio, em duas versões:

- `sdr/`: enlace real, com HackRF transmitindo e RTL-SDR recebendo.
- `simulado/`: o mesmo enlace com os rádios trocados por um modelo de canal (ruído AWGN), para comparação com o hardware.

Cada versão tem um flowgraph, um script de varredura (mede BLER e vazão e grava em CSV) e um script de análise (gera os gráficos com intervalo de confiança de Wilson de 95%).

---

## Estrutura do repositório

```
.
├── README.md
├── sdr/                              # enlace real (HackRF -> RTL-SDR)
│   ├── qpsk_5g_hw.grc                # flowgraph do GNU Radio Companion
│   ├── qpsk_5g_hw.py                 # flowgraph em Python
│   ├── varredura.py                  # varredura de ganhos/frequência/R -> CSV
│   ├── analise.py                    # CSV -> gráficos
│   ├── csv/                          # resultados brutos
│   │   ├── resultado_DDMM*.csv       # experimentos
│   │   ├── Csvs Antigos/             # experimentos antigos
│   │   └── graficos/                 # imagens geradas pelo analise.py
│   └── usados_tcc/                   # CSVs e gráficos usados no TCC
└── simulado/                         # enlace simulado
    ├── qpsk_5g_sim.grc               # flowgraph do GNU Radio Companion
    ├── qpsk_5g_sim.py                # flowgraph em Python
    ├── varredura.py                  # varredura de ganhos/ruído/R -> CSV
    ├── analise.py                    # CSV -> gráficos
    ├── csv/                          # resultados brutos
    │   ├── resultado_sim_DDMM*.csv   # experimentos
    │   └── graficos/                 # imagens geradas pelo analise.py
    └── usados_tcc/                   # CSVs e gráficos usados no TCC
```

---

## Requisitos

- GNU Radio 3.10 (o código foi gerado com 3.10.12) com `gr-fec`, `gr-digital`, `gr-filter`, `gr-channels` e interface Qt (PyQt5)
- Python 3
- `sdr/`: `gr-osmosdr`, necessita dos SDRs HackRF (TX) e RTL-SDR (RX)
- Análise: `numpy`, `pandas`, `matplotlib`

Os scripts `varredura.py` importam o flowgraph da própria pasta, então rode todos os comandos de dentro do diretório correspondente (`cd sdr` ou `cd simulado`).

---

## Parâmetros do enlace

Os parâmetros abaixo são definidos nos flowgraphs.

| Item | Valor |
|---|---|
| Modulação | QPSK, filtro RRC com roll-off 0,25 |
| Taxa de bits | 800 kbit/s |
| Taxa de símbolos | 400 kbaud |
| Amostras por símbolo | TX: 24 · RX: 6 |
| Código de canal | Polar 5G NR, decodificador SC (`fec.polar_decoder_sc`) |
| Bloco polar | $N = 1024$ bits codificados (padrão), $K = R \cdot N$ bits de informação |
| CRC | CRC-32 dentro dos $K$ bits (bits úteis por quadro = $K - 32$) |
| Numeração de quadros | 32 bits inseridos na frente dos dados pelo bloco *Contador* |
| Access code | 160 bits (`ACCESS_CODE_HEX`), correlação normalizada com limiar 0,6 |
| Taxa do código $R$ | Padrão 1/2 no flowgraph |

**Como a BLER é medida:** o TX numera os quadros. Em cada ponto da varredura, depois de um período de descarte, o script anota o número do próximo quadro que o TX vai gerar ($A$) e mede exatamente os quadros $A, A+1, \dots, A+N-1$. Cada quadro ou passa no CRC no RX ou conta como erro. Nada é estimado pelo tempo, então perdas no início, meio ou fim da janela entram na conta do mesmo jeito.

---

# Hardware (`sdr/`)

## `sdr/qpsk_5g_hw.py` e `qpsk_5g_hw.grc`

Flowgraph do enlace real, **interativo pelo terminal**. O `.grc` é o projeto editável no GNU Radio Companion; o `.py` é o flowgraph em Python, com os blocos Python embutidos no próprio arquivo e sem interface gráfica: o controle é feito por um prompt de comandos e um painel de medidores fixo no rodapé.

**Cadeia do TX:** Contador + dados aleatórios → CRC-32 → codificador polar → access code → QPSK → filtro RRC (interpolação) → HackRF.

**Cadeia do RX:** RTL-SDR → filtro RRC casado → sincronismo de símbolo → Costas Loop → LLRs → *Find Access Code* (testa as 4 rotações de fase) → decodificador polar SC → verificação do CRC → Medidor de BLER.

### Executar

```bash
python3 qpsk_5g_hw.py --modo tx          # só transmite (HackRF)
python3 qpsk_5g_hw.py --modo rx          # só recebe (RTL-SDR)
python3 qpsk_5g_hw.py                    # TX e RX no mesmo computador
python3 qpsk_5g_hw.py --R 1/3            # muda a taxa do código (padrão 1/2)
python3 qpsk_5g_hw.py --R 3/4 --N 512    # taxa e tamanho do bloco polar
python3 qpsk_5g_hw.py --rfrxgain 40 --iftxgain 20   # valores iniciais dos ganhos
```

| Opção | Descrição | Padrão |
|---|---|---|
| `--modo` | `tx`, `rx` ou `tx+rx` (com `tx` e `rx` separados, TX e RX podem rodar em computadores diferentes) | `tx+rx` |
| `--R` | Taxa do código polar `K/N` (aceita `1/3`, `0.5`, `3/4`). Igual no TX e no RX | `1/2` |
| `--N` | Bits codificados por bloco, potência de 2 até 1024. Igual no TX e no RX | `1024` |
| `--freq` | Frequência central inicial | `670M` |
| `--rftxgain` | Ganho RF do TX (amplificador do HackRF: 0 ou 14 dB) | `14` |
| `--iftxgain` | Ganho IF do TX | `30` |
| `--rfrxgain` | Ganho RF do RX | `30` |
| `--tx_args`, `--rx_args` | Argumentos do osmosdr para cada rádio | `hackrf=0`, `rtl=0` |

Um ganho passado em um modo que não o usa (por exemplo `--rfrxgain` com `--modo tx`) é ignorado, com um aviso.

### Interação em tempo de execução (terminal interativo)

Depois de iniciar, o programa não fecha: ele fica com o prompt `Comando (ENTER vazio encerra):` aberto e **você controla o rádio digitando comandos e apertando ENTER**. Tudo vale na hora, sem reiniciar o flowgraph.

**O que fazer em cada situação:**

| Quero... | Digite e aperte ENTER |
|---|---|
| **Zerar a BLER** (recomeçar a medição) | `reset` (também aceita `zerar` ou `r`) |
| Mudar o ganho RF do RX | `rfrxgain 40` |
| Mudar o ganho IF do TX | `iftxgain 20` |
| Mudar o ganho RF do TX (0 ou 14 dB) | `rftxgain 0` |
| Mudar a frequência | `freq 433e6` |
| Mudar vários de uma vez | `rftxgain 0, iftxgain 20` (também vale `rftxgain=0,iftxgain=20`) |
| Limpar o terminal (o painel fica) | `clear` (ou `limpar`) |
| **Encerrar o programa** | **ENTER sem digitar nada** |

- **Encerrar:** apertar ENTER com a linha vazia derruba o flowgraph e solta os rádios. `Ctrl+C` também encerra.
- **`reset`:** só funciona com RX ativo (`--modo rx` ou `tx+rx`). Em `--modo tx` o programa avisa que não há BLER para zerar.
- **Fatores disponíveis** dependem do modo: `freq` sempre; `rftxgain` e `iftxgain` se houver TX; `rfrxgain` se houver RX.
- **Validação:** o comando inteiro é conferido antes de ser aplicado. Se houver fator desconhecido, valor inválido ou número ímpar de palavras, nada é alterado e o programa mostra o uso.
- **Confirmação:** depois de uma mudança, o programa imprime o valor atual de todos os fatores (inclusive os que você não mexeu).
- **Histórico:** as setas ↑/↓ voltam aos comandos anteriores.

**Exemplo de sessão:**

```
Comando (ENTER vazio encerra): rfrxgain 40
Radio: freq = 670000000.0, rftxgain = 14.0, iftxgain = 30.0, rfrxgain = 40.0
Comando (ENTER vazio encerra): rftxgain 0, iftxgain 20
Radio: freq = 670000000.0, rftxgain = 0.0, iftxgain = 20.0, rfrxgain = 40.0
Comando (ENTER vazio encerra): reset
BLER zerada
Comando (ENTER vazio encerra):            <- ENTER vazio: encerra
```

> Boa prática: depois de mudar um ganho, dê `reset` para a BLER mostrada refletir só a nova condição.

**Painel fixo no rodapé** (atualizado a cada 0,5 s, não rola com o texto):

| Modo | O que o painel mostra |
|---|---|
| Com RX (`rx`, `tx+rx`) | `BLER`, `Vazão` (bit/s) e `Baudrate` (baud) |
| Só TX | Modo, frequência e ganhos RF/IF do TX |

Ao iniciar, o programa também imprime o código usado (`N`, `K`, `R`, bits úteis por quadro e vazão teórica), o access code e o limiar de detecção.

Observações:
- TX e RX precisam rodar a mesma versão do script, com os mesmos `--R` e `--N`, senão o RX não decodifica.
- O access code de 160 bits (`ACCESS_CODE_HEX`) não é compatível com a versão antiga de 32 bits: os dois lados precisam ser atualizados.

## `sdr/varredura.py`

Varre o enlace HackRF → RTL-SDR e grava BLER e vazão em CSV. Importa o `qpsk_5g_hw.py` da mesma pasta.

Cada variável aceita `INICIO FIM PASSO` (varre) ou `VALOR` (fixa). Começa do maior ganho.

```bash
python3 varredura.py --iftx 0 45 5 --rftx 14 --rfrx 0 50 10 -o saida.csv
```

| Opção | Descrição | Padrão |
|---|---|---|
| `--iftx` | Ganho IF do TX (HackRF), 0 a 47 dB | `0 30 5` |
| `--rftx` | Amplificador RF do TX: 0 ou 14 dB | `14` |
| `--rfrx` | Ganho RF do RX (RTL-SDR), 0 a 49,6 dB, em degraus discretos | `29.7` |
| `--freq` | Frequência central | `670e6` |
| `--R` | Taxa do código `K/N` (aceita `0.5` ou `1/2`). Valor fixa; `INICIO FIM PASSO` varre | `1/3 2/3 1/6` (1/3, 1/2 e 2/3) |
| `--N` | Tamanho do bloco polar, vale para toda a varredura | `1024` |
| `--amostras` | Duração da janela de medição, em amostras do RTL-SDR | `50e6` |
| `--erros` | Parâmetro de parada por número de erros | `0` |
| `--espera` | Tempo máximo (s) para o enlace subir antes de varrer | `30` |
| `--sobrescrever` | Sobrescreve o CSV de saída | |
| `--sem-painel` | Desliga o painel de progresso no rodapé | |
| `-o, --csv` | Nome do arquivo de saída | `resultado_DDMM.csv` |

Valores que o hardware não aceita são trocados pelo mais próximo.

Funcionamento:
- A varredura de ganhos roda inteira para o primeiro `R`, depois para o segundo, e assim por diante. O `R` só é definido na criação do flowgraph, então a cada troca ele é derrubado (soltando HackRF e RTL-SDR) e recriado; o script espera os rádios serem liberados e tenta reabri-los algumas vezes.
- Antes de varrer, espera o enlace subir: só começa quando os primeiros quadros certos saírem do CRC (até `--espera` segundos). Esses quadros também servem para medir o atraso TX→RX.
- Entre mudar um ganho e começar a medir, descarta 2,4e6 amostras do RTL-SDR (1 s).
- Num terminal, o progresso fica num painel fixo no rodapé (ponto atual, fase, quadros e erros da medição, tempo decorrido e restante).
- Se o RTL-SDR ficar 5 s sem entregar amostras, ou o TX ficar 5 s sem gerar quadros, o script considera que algo travou.

**Arquivo de saída:** sem `-o`, `resultado_DDMM.csv` (DD = dia, MM = mês) no 1º teste do dia e `resultado_DDMM1.csv`, `resultado_DDMM2.csv`, … nos seguintes (ex.: `2210`, `22101`, `22102`).

**Colunas do CSV:**

| Coluna | Significado |
|---|---|
| `N`, `K`, `R` | Parâmetros do código polar (ausentes em CSVs antigos) |
| `rftxgain`, `rfrxgain`, `iftxgain`, `freq` | Variáveis do ponto |
| `amostras` | Duração da janela de medição, em amostras do RTL-SDR |
| `quadros` | Número de quadros medidos |
| `erros` | Quadros perdidos ou com CRC errado |
| `bler` | `erros / quadros` |
| `vazao_bps` | Bits certos por segundo |
| `baud_rate` | Taxa de amostras entregue pelo RTL-SDR / sps (só confere o rádio, não o enlace) |
| `rajadas` | Quantas sequências de quadros perdidos |
| `maior_rajada` | Tamanho da maior sequência, em quadros |

## `sdr/analise.py`

Lê um ou mais CSVs de `sdr/varredura.py` e gera os gráficos de BLER e vazão com IC de Wilson de 95%.

```bash
python3 analise.py resultado_2210.csv
python3 analise.py resultado_2210.csv resultado_22101.csv --rotulo 2210=manhã --rotulo 22101=tarde
python3 analise.py resultado_2210.csv --x iftxgain --paineis rfrxgain
```

| Opção | Descrição |
|---|---|
| `csvs` | Um ou mais CSVs de varredura |
| `--saida` | Pasta de saída dos gráficos (padrão `graficos`) |
| `--x` | Força a variável do eixo x |
| `--paineis` | `VAR1[,VAR2]`: escolhe as variáveis dos quadros |
| `--limiar` | Limiar de BLER para definir "ponto operacional" (padrão 0,01) |
| `--rotulo` | `CHAVE=TEXTO`: nome da curva na legenda (repetível) |
| `--mostrar` | Abre os gráficos na tela |

**Saídas** (só imagens, em `--saida`): `<prefixo>_ic.png` (BLER × eixo x; pontos com 0 erros não são plotados) e `<prefixo>_vazao.png` (vazão × eixo x). O prefixo é o nome do CSV (se for um só) ou `comparacao` (se forem vários). O resumo de cada CSV (pontos operacionais, melhor ponto etc.) é impresso apenas no terminal.

**Como o gráfico é montado:**
- **Eixo x:** detectado sozinho. Entre `iftxgain`, `rfrxgain`, `freq` e `rftxgain`, é a variável com mais valores distintos dentro de um CSV (o `R` só vira eixo se nada mais variar).
- **Taxa `R`:** sempre uma cor. Com vários CSVs, o CSV é distinguido pelo marcador e pelo tipo de linha. O `R` só vira quadro se pedido em `--paineis`.
- **Quadros:** dependem de quantas variáveis (fora o `R`) variam além do eixo x:

  | Variáveis extras | Resultado |
  |---|---|
  | nenhuma | 1 quadro |
  | 1 (A) | 1 quadro por valor de A (em linhas de até 5) |
  | 2 (A, B) | grade: colunas = valores de A, linhas = valores de B |
  | 3 ou mais | a grade acima; as que sobram viram curvas (marcadores diferentes) |

- Sem `R` variando, cada CSV é uma curva de cor própria em todos os quadros, com o nome na legenda. O que não varia vai no título. Funciona com CSVs antigos (sem N, K e R) e novos.

---

# Simulado (`simulado/`)

## `simulado/qpsk_5g_sim.py` e `qpsk_5g_sim.grc`

Flowgraph do enlace simulado, **interativo por uma janela Qt**. O `.grc` é o projeto editável no GNU Radio Companion; o `.py` é o flowgraph em Python e depende dos módulos gerados pelo GRC na mesma pasta (`qpsk_5g_sim_defs.py` e `qpsk_5g_sim_epy_block_*.py`).

**Cadeia:** Contador + dados aleatórios → CRC-32 → codificador polar → access code → QPSK → filtro RRC → Throttle → ganhos → *Channel Model* (ruído AWGN, controlado por `noise_v`) → filtro RRC casado → sincronismo de símbolo → Costas Loop → LLRs → *Find Access Code* (testa as 4 rotações de fase) → decodificador polar SC → verificação do CRC → Medidor de BLER.

Não há rádio nem frequência: TX e RX rodam no mesmo processo.

### Executar

```bash
python3 qpsk_5g_sim.py                   # abre a janela com os controles e medidores
python3 qpsk_5g_sim.py --R 1/3 --N 512   # taxa e tamanho do bloco polar
```

| Opção | Descrição | Padrão |
|---|---|---|
| `--R` | Taxa do código polar `K/N` (ex.: `1/2`, `0.1`, `1/3`) | `1/2` |
| `--N` | Bits codificados por bloco, potência de 2 até 1024 | `1024` |
| `--tx-args`, `--rx-args` | Argumentos do osmosdr (aceitos pelo programa, herdados da versão de hardware; a simulação não usa rádio) | `hackrf=0`, `rtl=0` |

`--R` e `--N` só podem ser definidos ao abrir o programa; os controles da janela mexem apenas nos ganhos.

### Interação em tempo de execução

A janela é aberta com o enlace já rodando e se atualiza sozinha. Tudo é ajustado sem reiniciar o flowgraph.

**Controles:**

| Controle | Tipo | Faixa | Valor inicial |
|---|---|---|---|
| Ganho IF do TX (dB) | Slider | 0 a 47, passo 1 | 40 |
| Ganho RF do TX (dB) | Slider | 0 a 14 (no HackRF é um amplificador desligado/ligado: 0 ou 14 dB) | 0 |
| Ganho RF do RX (dB) | Slider | 0 a 49,6, passo 1 | 3,7 |
| Zerar BLER | Botão | | |

Os ganhos do TX (RF + IF) multiplicam o sinal antes do canal e o ganho do RX multiplica o sinal depois dele, como em dB de tensão (`10^(dB/20)`). A tensão de ruído do canal (`noise_v`, padrão 50) não tem slider; é uma variável do flowgraph, ajustada pela varredura (`--noise`).

**Medidores** (texto na janela):

| Medidor | O que mostra |
|---|---|
| Código | Parâmetros do código polar em uso (`N`, `K`, `R`, bits úteis, vazão teórica) |
| BLER | Taxa de quadros com erro, medida pela numeração de quadros |
| Vazão | Bits certos por segundo |
| Baudrate | Taxa de símbolos medida no RX (baud) |
| Amostras do RTL-SDR | Taxa de amostras que chega ao RX, em amostras/s |

O botão **Zerar BLER** reinicia a medição de BLER.

## `simulado/varredura.py`

Varre o enlace simulado e grava BLER e vazão em CSV. Importa o `qpsk_5g_sim.py` da mesma pasta.

Cada variável aceita `INICIO FIM PASSO` (varre) ou `VALOR` (fixa). Começa do melhor enlace (maior ganho, menor ruído). Todas as variáveis são ajustadas com a simulação rodando.

```bash
python3 varredura.py --iftx 0 45 5 --rftx 14 --rfrx 0 50 10 --noise 50 -o saida.csv
```

| Opção | Descrição | Padrão |
|---|---|---|
| `--iftx` | Ganho IF do TX, 0 a 47 dB | `0 40 5` |
| `--rftx` | Ganho RF do TX, 0 a 14 dB | `0` |
| `--rfrx` | Ganho RF do RX, 0 a 49,6 dB | `3.7` |
| `--noise` | Tensão de ruído do *Channel Model*, 0 ou mais | `50` |
| `--R` | Taxa do código `K/N` (aceita `0.5` ou `1/2`). Valor fixa; `INICIO FIM PASSO` varre | `1/3 2/3 1/6` (1/3, 1/2 e 2/3) |
| `--N` | Tamanho do bloco polar, vale para toda a varredura | `1024` |
| `--amostras` | Duração da janela de medição, em amostras do RX | `50e6` |
| `--erros` | Parâmetro de parada por número de erros | `0` |
| `--espera` | Tempo máximo (s) para o enlace subir antes de varrer | `30` |
| `--sem-painel` | Desliga o painel de progresso no rodapé | |
| `-o, --csv` | Nome do arquivo de saída | `resultado_sim_DDMM.csv` |

Valores fora dos limites são trocados pelo limite mais próximo.

Funcionamento:
- A varredura roda inteira para o primeiro `R`, depois para o segundo, e assim por diante. O `R` só é definido na criação do flowgraph, então a cada troca ele é derrubado e recriado.
- Antes de varrer, espera o enlace subir (até `--espera` segundos) com ruído 0 (`RUIDO_PARTIDA`), para o receptor travar mesmo que o ruído pedido seja alto. Esses primeiros quadros também medem o atraso TX→RX. Depois, o ruído passa ao valor do primeiro ponto, uma única vez por `R`.
- Entre mudar uma variável e começar a medir, descarta 2,4e6 amostras do RX.
- A simulação roda no ritmo que a CPU permitir, não necessariamente em tempo real. O script mede o ritmo real (amostras/s que chegam ao RX) durante o aquecimento e o atualiza a cada ponto, usando-o nas estimativas de tempo e no painel. O tempo estimado do começo só vale depois do aquecimento.
- Num terminal, o progresso fica num painel fixo no rodapé (ponto atual, fase, quadros e erros da medição, tempo decorrido e restante).

**Arquivo de saída:** sem `-o`, `resultado_sim_DDMM.csv` (DD = dia, MM = mês) no 1º teste do dia e `resultado_sim_DDMM1.csv`, `resultado_sim_DDMM2.csv`, … nos seguintes.

**Colunas do CSV:**

| Coluna | Significado |
|---|---|
| `N`, `K`, `R` | Parâmetros do código polar |
| `rftxgain`, `rfrxgain`, `iftxgain`, `noise_v` | Variáveis do ponto |
| `amostras` | Duração da janela de medição, em amostras do RX |
| `quadros` | Número de quadros medidos |
| `erros` | Quadros perdidos ou com CRC errado |
| `bler` | `erros / quadros` |
| `vazao_bps` | Bits certos por segundo, em tempo nominal (como se a simulação rodasse em tempo real) |
| `baud_rate` | Taxa de amostras entregue ao RX / sps, em tempo real (só confere a velocidade da simulação, não o enlace) |
| `rajadas` | Quantas sequências de quadros perdidos |
| `maior_rajada` | Tamanho da maior sequência, em quadros |

## `simulado/analise.py`

Lê um ou mais CSVs de `simulado/varredura.py` e gera os gráficos de BLER e vazão com IC de Wilson de 95%.

```bash
python3 analise.py resultado_sim_2211.csv
python3 analise.py resultado_sim_2211.csv resultado_sim_22111.csv --rotulo sim_2211=manhã --rotulo sim_22111=tarde
python3 analise.py resultado_sim_2211.csv --x iftxgain --paineis rfrxgain
```

| Opção | Descrição |
|---|---|
| `csvs` | Um ou mais CSVs de varredura |
| `--saida` | Pasta de saída dos gráficos (padrão `graficos`) |
| `--x` | Força a variável do eixo x |
| `--paineis` | `VAR1[,VAR2]`: escolhe as variáveis dos quadros |
| `--limiar` | Limiar de BLER para definir "ponto operacional" (padrão 0,01) |
| `--rotulo` | `CHAVE=TEXTO`: nome da curva na legenda (repetível) |
| `--mostrar` | Abre os gráficos na tela |

**Saídas** (só imagens, em `--saida`): `<prefixo>_ic.png` (BLER × eixo x; pontos com 0 erros não são plotados) e `<prefixo>_vazao.png` (vazão × eixo x). O prefixo é o nome do CSV (se for um só) ou `comparacao` (se forem vários). O resumo de cada CSV é impresso apenas no terminal.

**Como o gráfico é montado:**
- **Eixo x:** detectado sozinho. Entre `iftxgain`, `rfrxgain`, `freq` e `rftxgain`, é a variável com mais valores distintos dentro de um CSV (o `R` só vira eixo se nada mais variar). A coluna `noise_v` não é reconhecida como variável de varredura por este script.
- **Taxa `R`:** sempre uma cor. Com vários CSVs, o CSV é distinguido pelo marcador e pelo tipo de linha. O `R` só vira quadro se pedido em `--paineis`.
- **Quadros:** dependem de quantas variáveis (fora o `R`) variam além do eixo x:

  | Variáveis extras | Resultado |
  |---|---|
  | nenhuma | 1 quadro |
  | 1 (A) | 1 quadro por valor de A (em linhas de até 5) |
  | 2 (A, B) | grade: colunas = valores de A, linhas = valores de B |
  | 3 ou mais | a grade acima; as que sobram viram curvas (marcadores diferentes) |

- Sem `R` variando, cada CSV é uma curva de cor própria em todos os quadros, com o nome na legenda. O que não varia vai no título.

---

# Observação final

Este README.md foi feito auxiliado por IA, apesar de ter feito uma revisão, ainda há possibilidade de erros, portanto, caso haja algum, aceito sugestões de alterações. 