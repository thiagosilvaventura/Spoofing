Mobile Finger Prints
### Simulacao de fingerprints, deteccao de inconsistencias e correlacao entre dispositivos

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.x-blue?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Streamlit-Interface-red?logo=streamlit&logoColor=white" />
  <img src="https://img.shields.io/badge/Pillow-Manipulacao%20de%20imagens-yellow" />
  <img src="https://img.shields.io/badge/Status-Educacional-8A2BE2" />
</p>

<img width="1091" height="873" alt="image" src="https://github.com/user-attachments/assets/3ac712ed-1b6c-4dda-a640-58a0f95e47ed" />

---

## 🧬 Sobre o projeto

Eu criei o **Mobile Finger Prints** ou  para simular como sistemas de deteccao de fraude e controle de risco podem identificar inconsistencias nas caracteristicas de dispositivos utilizados por usuarios.

A aplicacao gera perfis sinteticos de smartphones Android e iOS, atribuindo a cada dispositivo um conjunto de caracteristicas relacionadas ao navegador, hardware, GPU, sistema operacional, sensores e conexao de rede.

A partir desses perfis, eu introduzi alteracoes em determinados atributos, criando o que denominei *quimeras*: dispositivos cujas informacoes apresentam contradicoes entre si.

O objetivo e demonstrar como a analise conjunta de diferentes sinais pode revelar caracteristicas artificiais, incompatibilidades tecnicas e semelhancas entre contas que compartilham determinados padroes.

## 🎯 Objetivo educacional

O projeto foi desenvolvido como um laboratorio visual para estudar conceitos utilizados em:

- Device fingerprinting;
- Browser fingerprinting;
- Deteccao de automacao e emuladores;
- Analise de consistencia entre atributos;
- Identificacao de anomalias;
- Correlacao entre usuarios e dispositivos;
- Deteccao de padroes compartilhados entre contas;
- Analise de sinais de rede e geolocalizacao.

Em vez de trabalhar com dados reais de usuarios, eu utilizei perfis sinteticos e cenarios controlados. Isso permite observar como uma alteracao isolada pode afetar a coerencia de um dispositivo e como diferentes inconsistencias podem ser relacionadas entre multiplos perfis.

---

## ⚙️ Como funciona

A aplicacao esta organizada em tres etapas principais.

### 01. Selecao das camadas

Eu dividi os atributos em sete categorias:

| Categoria | O que representa |
|---|---|
| 🌐 Browser | Identificacao do navegador e caracteristicas da comunicacao HTTP |
| 🔧 Hardware | Modelo, memoria, processador e caracteristicas da tela |
| 🎨 Graphics / WebGL | Informacoes da GPU e comportamento de renderizacao |
| 🧬 Kernel / Network | Sistema operacional e caracteristicas da pilha de rede |
| 📡 Sensors | Sensores fisicos e informacoes da bateria |
| 🧩 Software / Automation | Indicios de automacao, emulacao e ambiente de execucao |
| 🌍 Locale / Geo-network | Localizacao, idioma, fuso horario e caracteristicas da conexao |

Eu tambem implementei selecao individual dos atributos, permitindo definir quais caracteristicas serao exibidas e verificadas durante a simulacao.

### 02. Configuracao da simulacao

A interface permite controlar tres parametros:

| Parametro | Significado |
|---|---|
| Celulares (usuarios) | Quantidade de perfis sinteticos gerados |
| Celulares com quimera (%) | Proporcao de dispositivos que receberao inconsistencias |
| Campos trocados neles (%) | Intensidade das alteracoes aplicadas aos atributos selecionados |

A geracao utiliza uma semente aleatoria (*seed*), permitindo manter os resultados deterministas dentro de uma mesma configuracao.

Cada dispositivo recebe um perfil de referencia, baseado em um catalogo ilustrativo de aparelhos Android e iOS.

### 03. Analise visual e correlacao

Depois da geracao, eu apresento os dispositivos em uma interface que simula a tela de smartphones.

Cada atributo e exibido com seu respectivo valor e classificacao:

- 🔵 **Factivel:** os atributos selecionados estao coerentes com o perfil de referencia.
- 🔴 **Quimera:** pelo menos um atributo apresenta incompatibilidade.

Quando uma inconsistencia e identificada, a interface apresenta uma explicacao sobre o motivo da classificacao.

Tambem implementei um mecanismo de correlacao entre dispositivos. Ele compara os atributos incoerentes de diferentes usuarios e cria ligacoes quando encontra campos compartilhados.

| Ligacao | Interpretacao |
|---|---|
| 🔴 Linha vermelha continua | Dois usuarios compartilham exatamente o mesmo valor incoerente |
| 🟠 Linha pontilhada | Dois usuarios apresentam inconsistencia no mesmo atributo, mas com valores diferentes |

A primeira situacao representa uma correspondencia mais especifica. A segunda representa uma semelhanca estrutural, que isoladamente possui menor poder de associacao.

<img width="920" height="558" alt="image" src="https://github.com/user-attachments/assets/b3be50fb-eced-4d73-834b-c67094d5b478" />



<img width="1712" height="783" alt="image" src="https://github.com/user-attachments/assets/b9e6ffd0-9bcd-49f6-a54f-a1b7e1d849db" />




---

## 📊 Atributos analisados

Eu organizei os atributos em sete grupos, cada um representando uma camada diferente da identidade tecnica de um dispositivo.

### 🌐 1. Browser

| Atributo | Significado |
|---|---|
| `ua` | User-Agent. Identifica o navegador, sistema operacional e tipo de dispositivo declarados na requisicao. |
| `ch_ua` | Client Hints. Informacoes complementares sobre navegador, versao e plataforma. |
| `nav_platform` | Plataforma reportada pela propriedade `navigator.platform`. |
| `tls` | Familia do cliente TLS utilizada na conexao segura. |
| `h2` | Ordem dos pseudo-headers utilizados na comunicacao HTTP/2. |
| `feat` | Compatibilidade entre a versao declarada do navegador e as funcionalidades suportadas. |

### 🔧 2. Hardware

| Atributo | Significado |
|---|---|
| `model` | Modelo do aparelho informado pelo dispositivo. |
| `cores` | Quantidade de processadores logicos reportada por `hardwareConcurrency`. |
| `mem` | Memoria aproximada do dispositivo reportada por `deviceMemory`, em GB. |
| `touch` | Quantidade maxima de pontos de toque simultaneos, obtida por `maxTouchPoints`. |
| `screen` | Resolucao da tela e densidade de pixels representada pelo DPR. |
| `viewport` | Comparacao entre a area visivel do navegador e as dimensoes da tela. |

### 🎨 3. Graphics / WebGL

| Atributo | Significado |
|---|---|
| `renderer` | Identificacao do renderizador grafico reportado pelo WebGL. |
| `vendor` | Fabricante da GPU informado pelo WebGL. |
| `ext` | Conjunto de extensoes WebGL suportadas pelo ambiente grafico. |
| `max_tex` | Limite maximo de tamanho de textura suportado pela GPU. |
| `canvas` | Hash utilizado para representar a estabilidade do fingerprint gerado pelo Canvas. |
| `audio` | Fingerprint sintetico de audio utilizado para comparar a consistencia entre leituras. |

### 🧬 4. Kernel / Network

| Atributo | Significado |
|---|---|
| `os_ver` | Versao do sistema operacional associada ao perfil. |
| `kernel` | Kernel inferido a partir das caracteristicas do sistema. |
| `ttl` | Time To Live inicial estimado dos pacotes IP. |
| `tcp` | Sequencia de opcoes TCP associada a pilha de rede do sistema. |

### 📡 5. Sensors

| Atributo | Significado |
|---|---|
| `accel` | Acelerometro. Simula medidas de aceleracao nos eixos X, Y e Z. |
| `gyro` | Giroscopio. Simula velocidade angular nos tres eixos. |
| `mag` | Magnetometro. Simula a intensidade do campo magnetico em microteslas (µT). |
| `batt` | Estado da bateria, percentual de carga e condicao de carregamento. |

### 🧩 6. Software / Automation

| Atributo | Significado |
|---|---|
| `webdriver` | Indicadores de automacao associados ao WebDriver e navegadores headless. |
| `fonts` | Conjunto de fontes instaladas, utilizado para comparar a compatibilidade com o sistema declarado. |
| `build` | Propriedades de build utilizadas para identificar caracteristicas de emuladores e simuladores. |
| `webview` | Motor WebView e sua compatibilidade com o sistema e navegador declarados. |

### 🌍 7. Locale / Geo-network

| Atributo | Significado |
|---|---|
| `tz` | Fuso horario e regras de horario de verao (DST). |
| `lang` | Idiomas e preferencias declarados pelo navegador por meio de Accept-Language. |
| `ip` | Pais associado ao endereco IP utilizado no perfil. |
| `webrtc` | Comparacao entre a localizacao associada ao IP WebRTC e ao IP HTTP. |
| `rtt` | Tempo de ida e volta da comunicacao em relacao a distancia geografica estimada. |
| `asn` | Classe da rede associada ao IP, como operadora movel, provedor residencial, datacenter ou VPN. |

---

## 🧮 Tecnicas matematicas e computacionais

Uma parte importante do projeto foi a implementacao de metricas para comparar atributos de diferentes naturezas. Nem todos os dados podem ser avaliados por igualdade direta: sequencias, conjuntos, vetores e coordenadas exigem abordagens distintas.

### Distancia de Levenshtein

Eu implementei a distancia de Levenshtein para medir quantas operacoes seriam necessarias para transformar uma sequencia em outra.

As operacoes consideradas sao:

- Insercao;
- Remocao;
- Substituicao.

Utilizei essa tecnica para comparar sequencias de opcoes TCP, pseudo-headers HTTP/2 e identificadores de modelos e renderizadores.

Um resultado igual a zero indica sequencias identicas.

### Indice de Jaccard

Utilizei o indice de Jaccard para comparar conjuntos de elementos.

A metrica considera a intersecao entre dois conjuntos em relacao a sua uniao:

`J(A, B) = |A ∩ B| / |A ∪ B|`

No projeto, ela e aplicada principalmente na comparacao de extensoes WebGL e fontes instaladas.

Quanto mais proximo de 1, maior a semelhanca entre os conjuntos.

### Distancia de Hamming

Eu utilizei a comparacao de bits para avaliar alteracoes no hash sintetico do Canvas.

A distancia de Hamming representa a quantidade de posicoes diferentes entre duas sequencias de mesmo comprimento.

No codigo, a comparacao e feita por meio de operacoes XOR e contagem de bits diferentes.

### Similaridade de cosseno

Implementei a similaridade de cosseno para comparar vetores numericos associados ao fingerprint de audio.

`cos(θ) = (A · B) / (||A|| × ||B||)`

O resultado permite observar o quanto dois vetores apontam para direcoes semelhantes.

Valores proximos de 1 representam alta similaridade.

### Formula de Haversine

Utilizei a formula de Haversine para calcular distancias geograficas entre coordenadas de latitude e longitude.

A tecnica considera a curvatura aproximada da Terra e retorna a distancia em quilometros.

No projeto, ela e utilizada na comparacao entre a localizacao geografica associada ao IP HTTP e ao IP WebRTC.

### Analise estatistica dos sensores

Para os sensores, implementei calculos de:

- Media dos valores observados;
- Magnitude dos vetores;
- Desvio padrao populacional.

Essas medidas permitem comparar a variacao dos sinais simulados com intervalos fisicos definidos no codigo.

### Viabilidade fisica do RTT

Eu tambem implementei uma verificacao baseada na velocidade aproximada de propagacao da luz em fibra optica.

A distancia geografica e utilizada para estimar um limite minimo teorico de latencia. Em seguida, o RTT simulado e comparado com esse limite.

A ideia e demonstrar como uma medida de rede pode ser confrontada com uma restricao fisica.

---

## 🔗 Correlacao entre usuarios

A funcao `build_links()` compara os atributos incoerentes dos dispositivos e identifica campos compartilhados.

O processo funciona da seguinte maneira:

1. Eu separo os usuarios que possuem pelo menos uma inconsistencia.
2. Extraio os atributos classificados como incoerentes.
3. Comparo cada usuario com os anteriores.
4. Identifico os campos que aparecem nos dois perfis.
5. Verifico se os valores encontrados sao exatamente iguais.
6. Classifico a ligacao como forte ou fraca.

A comparacao utiliza dois criterios:

**Ligacao forte:** os usuarios compartilham o mesmo atributo incoerente e exatamente o mesmo valor.

**Ligacao fraca:** os usuarios compartilham um atributo incoerente, mas apresentam valores diferentes.

Esse mecanismo ilustra como a analise de correlacao pode ir alem da comparacao de identificadores isolados. Mesmo quando os valores mudam, a repeticao de determinadas caracteristicas pode revelar uma estrutura compartilhada.

---

## 🛠️ Bibliotecas utilizadas

| Biblioteca | Aplicacao no projeto |
|---|---|
| `streamlit` | Criacao da interface interativa, controles, sliders, seletores, botoes e gerenciamento de estado. |
| `streamlit.components.v1` | Incorporacao de componentes HTML, CSS e JavaScript na interface. |
| `Pillow (PIL)` | Criacao, manipulacao e exportacao de imagens PNG. |
| `hashlib` | Geracao de hashes utilizados nos fingerprints sinteticos. |
| `random` | Geracao de valores aleatorios e simulacao de variacoes nos atributos. |
| `math` | Operacoes matematicas, vetores, distancias e calculos geometricos. |
| `statistics` | Calculo de desvio padrao populacional. |
| `json` | Serializacao e desserializacao dos perfis de usuarios. |
| `io` | Manipulacao de arquivos em memoria por meio de buffers. |
| `zipfile` | Criacao de arquivos ZIP contendo imagens exportadas. |
| `html.escape` | Tratamento de caracteres especiais antes da insercao de conteudo em HTML. |

### Tecnologias de interface

A interface tambem utiliza:

- **HTML:** estrutura dos componentes visuais que representam os smartphones.
- **CSS:** estilizacao, cores, animacoes, indicadores e organizacao dos elementos.
- **JavaScript:** desenho dinamico das ligacoes entre dispositivos.
- **SVG:** representacao grafica das conexoes entre os perfis.

---

## 🖼️ Recursos visuais e exportacao

Eu implementei dois mecanismos de renderizacao:

**Interface interativa**

Os dispositivos sao exibidos em cartoes que simulam smartphones. As inconsistencias recebem destaque visual, enquanto as ligacoes entre usuarios sao desenhadas dinamicamente.

**Renderizacao com Pillow**

Tambem implementei uma representacao estatica dos dispositivos, permitindo exportar os resultados sem depender da interface interativa.

A aplicacao oferece tres modalidades de exportacao:

| Formato | Conteudo |
|---|---|
| PNG individual | Imagem de um dispositivo especifico |
| PNG geral | Uma imagem com todos os dispositivos e suas ligacoes |
| ZIP | Arquivo compactado com os PNG individuais |

Tambem implementei a opcao de ajustar individualmente ou em conjunto os dispositivos com inconsistencias. Esse ajuste substitui os valores alterados pelos valores coerentes do perfil de referencia.

---

## ▶️ Como executar

### 1. Instalar as dependencias

```bash
pip install streamlit pillow
```

### 2. Executar a aplicacao

```bash
streamlit run QUIM_001.py
```

Substitua `QUIM_001.py` pelo nome utilizado no arquivo.

### 3. Acessar a interface

Apos iniciar o Streamlit, a aplicacao sera disponibilizada no endereco local indicado no terminal.

---

## 🧪 Estrutura logica do codigo

Organizei o codigo em blocos funcionais:

| Bloco | Responsabilidade |
|---|---|
| Matematica auxiliar | Implementacao das metricas de comparacao e funcoes matematicas |
| Catalogos | Definicao dos perfis sinteticos de dispositivos, GPUs, redes e localidades |
| Registro de atributos | Associacao entre atributos, categorias, regras e funcoes de validacao |
| Geracao de usuarios | Criacao dos perfis e aplicacao das inconsistencias |
| Correlacao | Identificacao de atributos compartilhados entre usuarios |
| Palco HTML | Montagem dos smartphones e das ligacoes com HTML, CSS, JavaScript e SVG |
| Renderizacao PNG | Criacao das imagens estaticas utilizando Pillow |
| Interface Streamlit | Controles, simulacao, visualizacao, ajustes e exportacao |

---




<p align="center">
  <strong>Emulators - Mobile Finger Prints</strong><br/>
  <sub>Um laboratorio visual sobre identidade digital, consistencia de dispositivos e correlacao de sinais.</sub>
</p>
