<div align="center">
  <img width="1024" height="256" alt="StNotes" src="./assets/banner.svg" />
</div>

<br>

-----

<div align="center">
  <strong>Tutorial passo a passo para criar apresentações editoriais e técnicas em Python com o StNotes.</strong>
</div>

<br>

<p align="center">
  <a href="#primeiros-passos">Primeiros Passos</a> •
  <a href="#layout-editorial-e-paginação">Layout Editorial</a> •
  <a href="#componentes-visuais">Componentes</a> •
  <a href="#componentes-interativos">Interatividade</a> •
  <a href="#modularização-e-assets">Modularização</a> •
  <a href="#personalização-de-tema">Tema</a> •
  <a href="./ASSETS.md">Catálogo de Assets</a> •
  <a href="./README.md">README</a>
</p>

-----

<br>

|**Sobre este Tutorial**|
|-|
|Este guia acompanha a criação de uma apresentação completa do zero usando o **StNotes** — desde a instalação e o primeiro slide até composições em duas colunas com ilustrações, modo paginado, destaques em texto/tabelas, modularização com `SlideSection` e personalização de `PresentationTheme`.|

<br>

-----

<br>

## **Primeiros Passos**
<br>

<details open>
  <summary><strong>Sua Primeira Apresentação em 4 Passos</strong></summary>

<br>

1 ) **Instale o pacote no seu ambiente virtual:**

```bash
pip install -e .
# ou diretamente do GitHub:
# pip install git+https://github.com/OfAndreS/StNotes.git
```

2 ) **Crie a pasta de projeto automaticamente via CLI (ou baixe apenas os assets):**

```bash
# Opção rápida: gera estrutura base completa (.streamlit/config.toml, src/app.py, sections/, assets/)
stnotes init MinhaApresentacao --title "Data Discovery" --with-assets

# Ou manualmente em uma pasta enxuta:
mkdir -p MinhaApresentacao && cd MinhaApresentacao
stnotes assets ./assets
```

Estrutura gerada:

```bash
MinhaApresentacao/
├── assets/
│   ├── discovery_cover.png
│   ├── coverage_laptop.png
│   └── ... (61 ilustrações PNG, SVG estáticos e SVG animados — veja ./ASSETS.md)
└── app.py
```

3 ) **Crie o arquivo `app.py` usando o context manager `Presentation`:**

```python
from pathlib import Path
from stnotes import Presentation

ASSETS_DIR = Path(__file__).resolve().parent / "assets"

with Presentation(
    title="Data Discovery",
    assets_dir=ASSETS_DIR,
    auto_number=False,
    brand_label="Data Discovery",
    show_toc=True,
) as deck:
    deck.cover(
        title="Data Discovery",
        subtitle="Mapeamento, classificação e governança de dados sensíveis",
        date="2026",
        image="discovery_cover.png",
        image_position="right",
    )

    deck.topic("Visão Geral", kicker="Contexto")
    deck.paragraph(
        "O StNotes centraliza tipografia, espaçamento, assets e componentes "
        "para você escrever apresentações legíveis diretamente em Python."
    )
```

4 ) **Execute com o Streamlit:**

```bash
streamlit run app.py
```

<div align="center">
  <img width="880" alt="Resultado do primeiro exemplo no StNotes" src="./assets/tutorial/step_01_primeira_apresentacao.png" />
</div>

</details>

<br>

-----

<br>

## **Layout Editorial e Paginação**
<br>

<details>
  <summary><strong>Capas em Duas Colunas, <code>split_slide</code> e Modo Paginado</strong></summary>

<br>

1 ) **Capa assimétrica (`image_position="right"`):**

Posiciona título, subtítulo e metadados à esquerda e a ilustração à direita, com o cabeçalho discreto (`brand_label`) no topo esquerdo.

```python
deck.cover(
    title="Data Discovery",
    date="20 Julho, 2026",
    image="discovery_cover.png",
    image_position="right",
)
```

2 ) **Slides em duas colunas (`split_slide`):**

Alterne `media_position` entre `"left"` e `"right"`, defina a altura da mídia com `media_vertical_align` (`"top"`, `"center"` ou `"bottom"`) ou use `title_bottom=True` para posicionar o título abaixo do parágrafo:

```python
deck.split_slide(
    "Amplitude de cobertura",
    "A solução deve mapear bancos de dados, pastas compartilhadas e nuvem.",
    media="coverage_laptop.png",
    media_position="left",
    media_vertical_align="bottom",  # "top" | "center" | "bottom"
    kicker="Cobertura",
)

deck.split_slide(
    "Capacidade de Correção",
    "Sistemas modernos aplicam medidas de segurança automaticamente.",
    media="remediation_analytics.png",
    media_position="right",
    media_vertical_align="center",
    title_bottom=True,
    kicker="Automação",
)
```

<div align="center">
  <img width="880" alt="Layout editorial em duas colunas com split_slide" src="./assets/tutorial/step_02_split_slide.png" />
</div>

3 ) **Modo apresentação paginado (`paginated=True`):**

Por padrão, o conteúdo é exibido em fluxo vertical contínuo (ideal para rolagem e leitura). Ative `paginated=True` para renderizar **um slide por tela** com barra `← Anterior | X / N | Próximo →`:

```python
with Presentation(
    title="Data Discovery",
    assets_dir=ASSETS_DIR,
    auto_number=False,
    brand_label="Data Discovery",
    paginated=True,
) as deck:
    ...
```

<div align="center">
  <img width="880" alt="Modo apresentação paginado slide a slide" src="./assets/tutorial/step_02_paginado.png" />
</div>

| Parâmetro de `Presentation` | Padrão | Descrição |
|---|---|---|
| `auto_number` | `True` | Numera tópicos (`01 ) - ...`) e subtópicos (`1.1 ) ...`) automaticamente. |
| `brand_label` | `None` | Exibe um cabeçalho discreto com ícone geométrico colorido na capa. |
| `repeat_brand_kicker` | `False` | Repete o `brand_label` em todos os tópicos no modo scroll contínuo. |
| `paginated` | `False` | Renderiza um slide por vez com controles de navegação inferior. |
| `show_toc` | `False` | Gera sumário clicável automático na barra lateral. |

</details>

<br>

-----

<br>

## **Componentes Visuais**
<br>

<details>
  <summary><strong>Callouts, Galerias, Mermaid, Código e Dados Estruturados</strong></summary>

<br>

1 ) **Hierarquia de subtítulos e notas (`subtopic` e `callout`):**

```python
deck.subtopic("Classificação por nível de confiança")
deck.callout(
    "Pontuações abaixo de 0.50 exigem revisão antes de bloqueios automáticos.",
    title="Atenção a falsos positivos",
    variant="warning",  # info | success | warning | danger | neutral
)
```

2 ) **Galerias de imagens e diagramas Mermaid (`image_gallery` e `mermaid`):**

```python
deck.image_gallery(
    [
        ("discovery_analytics.svg", "Visão analítica"),
        ("classification_nodes.svg", "Grafo de classificação"),
    ],
    columns=2,
    bordered=True,
)

deck.mermaid(
    """
    flowchart LR
        Entrada[Documento] --> Classificador[Modelo PII]
        Classificador --> Acao[Anonimização]
    """,
    caption="Fluxo simplificado de processamento.",
)
```

<div align="center">
  <img width="880" alt="Diagrama Mermaid, callout e galeria em duas colunas" src="./assets/tutorial/step_03_mermaid_galeria.png" />
</div>

3 ) **Blocos de código e demonstração ao vivo (`code_block` e `live_code`):**

```python
deck.code_block(
    """
    x = 21 * 2
    print(x)
    """,
    language="python",
    output=42,
)

with deck.live_code():
    texto = "CPF: 123.456.789-00"
    protegido = texto.replace("123.456.789-00", "***.***.***-**")

deck.output_box(f"**Resultado:** `{protegido}`", as_markdown=True)
```

4 ) **Texto destacado e tabelas estilizadas (`highlighted_text` e `styled_table`):**

```python
from stnotes import HighlightLevel, HighlightSpan

texto = "Contato: ana@empresa.com — CPF 123.456.789-00"
spans = [
    HighlightSpan.from_score(9, 24, "EMAIL", 0.98),
    HighlightSpan(31, 45, "CPF", level=HighlightLevel.HIGH),
]
deck.highlighted_text(texto, spans=spans)

deck.styled_table(
    {
        "Campo": ["E-mail", "CPF"],
        "Exemplo": ["ana@empresa.com", "123.456.789-00"],
    },
    highlights={("Exemplo", 0): [HighlightSpan.from_score(0, 15, "EMAIL", 0.98)]},
)
```

<div align="center">
  <img width="880" alt="Texto marcado, callout, tabela estilizada e live_code" src="./assets/tutorial/step_03_dados_codigo.png" />
</div>

5 ) **Cartões de revelação interativos (`reveal_card`), listas (`bullets`) e KPIs (`metrics`):**

Para perguntas ao vivo, flashcards ou ocultação de spoilers antes da explicação oral, use `deck.reveal_card(...)` (suporta texto, lista de parágrafos ou função `callable` com código/gráficos), além de `deck.bullets([...])` e `deck.metrics([...])`:

```python
deck.bullets(
    [
        "Desacoplamento temporal via eventos",
        "Contratos imutáveis entre domínios",
    ]
)

deck.metrics(
    [
        ("MTTR Médio", "< 7 min", "Redução de 83% em piloto"),
        ("Cobertura", "99.4%", "Bancos, buckets e endpoints"),
    ]
)

deck.reveal_card(
    prompt="Por que evitar banco de dados compartilhado entre microsserviços?",
    answer="Cria acoplamento temporal e de esquema, impedindo deploys independentes.",
    title="Flashcard de Arquitetura",
    kicker="Pergunta 01",
    reveal_label="Revelar resposta",
    hide_label="Ocultar resposta",
)
```

<div align="center">
  <img width="880" alt="Cartão de revelação interativo no estilo editorial" src="./assets/tutorial/step_03_reveal_card.png" />
</div>

</details>

<br>

-----

<br>

## **Componentes Interativos**
<br>

<details open>
  <summary><strong>Quizzes, Placar, Stepper, Comparador, Checklist, Áudio Editorial, LaTeX e Widgets</strong></summary>

<br>

Todos os componentes interativos mantêm a moldura `#000000` (`1.5px`), fonte `DM Sans`, asteriscos coloridos e persistência automática em `st.session_state` (inclusive quando `paginated=True`).

1 ) **Questionários e placar final (`quiz` e `quiz_summary`):**

```python
deck.quiz(
    "Qual componente evita sobrecarga em serviços degradados?",
    ["Timeout maior", "Circuit Breaker", "Banco compartilhado"],
    answer_index=1,
    explanation="O Circuit Breaker interrompe chamadas falhas e protege o serviço.",
    title="Questão 01",
    key="q_resiliencia",
)

# Ao final da apresentação ou da seção:
deck.quiz_summary(title="Placar Consolidado")
```

2 ) **Seletor de etapas (`step_tabs`) e comparador (`compare_toggle`):**

Ambos aceitam texto simples, lista de parágrafos ou função `callable` (para renderizar código, Mermaid ou `highlighted_text` dentro da aba selecionada):

```python
deck.step_tabs(
    [
        ("Descoberta", "Mapeia bancos e arquivos sensíveis."),
        ("Mascaramento", lambda: deck.code_block("masked = mask_cpf(cpf)")),
    ],
    title="Pipeline em Etapas",
    key="pipeline_steps",
)

deck.compare_toggle(
    "Antes (Exposto)",
    "Prompt com CPF real enviado para API externa.",
    "Depois (Protegido)",
    "Prompt mascarado com tokens efêmeros.",
    title="Proxy de Privacidade",
    key="proxy_cmp",
)
```

<div align="center">
  <img width="880" alt="Stepper interativo, quiz e placar no StNotes" src="./assets/tutorial/step_06_quiz_stepper.png" />
</div>

3 ) **Checklist interativa (`checklist`) e `reveal_card` com `callable`:**

```python
deck.checklist(
    [
        "Catálogo de dados sensíveis mapeado",
        "Mascaramento automático antes de LLMs",
        "Alertas integrados a runbooks",
    ],
    title="Checklist de Prontidão",
    default_checked=[True, False, False],
    key="readiness_chk",
)

deck.reveal_card(
    prompt="Como encapsular uma seção reutilizável?",
    answer=lambda: deck.code_block("class MinhaSecao(SlideSection): ..."),
    title="Boas Práticas",
    key="reveal_fn",
)
```

4 ) **Combinando widgets nativos do Streamlit (`st.slider` e `st.sidebar.toggle`):**

```python
import streamlit as st
from stnotes import HighlightSpan, Presentation

paginado = st.sidebar.toggle("Modo paginado", value=False)
limiar = st.slider("Limiar mínimo para nível ALTO", 0.55, 0.98, 0.75, 0.05)

with Presentation(title="Demo Interativa", paginated=paginado, show_toc=True) as deck:
    deck.highlighted_text(
        "Contato: ana@empresa.com",
        spans=[HighlightSpan.from_score(9, 24, "EMAIL", 0.90, high_threshold=limiar)],
    )
```

<div align="center">
  <img width="880" alt="Comparador, checklist interativa e placar no StNotes" src="./assets/tutorial/step_06_compare_checklist.png" />
</div>

5 ) **Player de áudio editorial e playlist (`audio` e `audio_playlist`):**

Reproduza narrações, entrevistas ou demonstrações sonoras no mesmo sistema visual dos cards interativos — com asterisco colorido, barra de progresso interativa, saltos de `-10s`/`+10s`, controle de volume, seletor de velocidade (`1x`–`2x`), transcrição colapsável e suporte a arquivos locais via `AssetManager`, `bytes` ou URLs:

```python
from stnotes import AudioTrack, Presentation

with Presentation(title="Áudio Editorial — StNotes", assets_dir="assets") as deck:
    deck.audio(
        "narracao_eventos.mp3",
        title="Narração — Arquitetura Orientada a Eventos",
        subtitle="Resumo em áudio dos principais trade-offs de desacoplamento",
        kicker="Áudio",
        transcript=(
            "Neste trecho revisamos por que filas assíncronas reduzem o acoplamento "
            "temporal entre microsserviços e aumentam a resiliência a picos de tráfego."
        ),
        border="black",
    )

    deck.audio_playlist(
        [
            AudioTrack(
                source="01_descoberta.mp3",
                title="Descoberta de Dados Sensíveis",
                subtitle="Mapeamento automático em bancos e buckets",
                transcript="Etapa inicial de descoberta e catalogação de fontes de dados.",
            ),
            AudioTrack(
                source="02_classificacao.mp3",
                title="Classificação com Modelos e Regras",
                subtitle="Detecção de PII por nível de confiança",
            ),
            AudioTrack(
                source="03_mascaramento.mp3",
                title="Mascaramento Antes de LLMs",
                subtitle="Tokenização efêmera e restauração segura",
            ),
        ],
        title="Trilha do Workshop — Privacidade de Dados",
        kicker="Playlist",
        border="black",
    )
```

<div align="center">
  <img width="880" alt="Player de áudio editorial e playlist no StNotes" src="./assets/tutorial/step_06_audio.png" />
</div>

6 ) **Equações LaTeX em card editorial (`latex`):**

Exiba equações matemáticas via KaTeX nativo do Streamlit dentro de cards padronizados com borda configurável (`"black"`, `"grey"` ou `"none"`), título, kicker com asterisco colorido e legenda opcional — removendo automaticamente delimitadores externos `$$...$$` ou `\[...\]`:

```python
from stnotes import Presentation

with Presentation(title="Equações LaTeX — StNotes") as deck:
    deck.latex(
        r"\hat{s}(t) = \text{iSTFT}\left(M \odot |Y| \cdot e^{j\phi_Y}\right)",
        title="Reconstrução no Domínio Tempo-Frequência",
        kicker="Equação Principal",
        caption="A máscara suave M filtra a magnitude mantendo a fase original do sinal.",
        border="black",
    )

    deck.latex(
        r"""
        \mathcal{L}(\hat{s}, s) =
        10\,\mathcal{L}_{\text{Wav-L1}}(\hat{s}, s)
        + \mathcal{L}_{\text{MR-STFT}}(\hat{s}, s)
        - 0{,}05\,\text{SI-SDR}(\hat{s}, s)
        """,
        title="Função de Perda Composta",
        kicker="Treinamento",
        border="grey",
    )
```

<div align="center">
  <img width="880" alt="Equações LaTeX em cards editoriais no StNotes" src="./assets/tutorial/step_06_latex.png" />
</div>

</details>

<br>

-----

<br>

## **Modularização e Assets**
<br>

<details>
  <summary><strong>Dividindo Apresentações Grandes com <code>SlideSection</code> e <code>AssetManager</code></strong></summary>

<br>

1 ) **Estrutura recomendada para projetos maiores:**

```bash
MinhaApresentacao/
├── assets/
│   ├── discovery_cover.png
│   └── coverage_laptop.png
├── sections/
│   ├── __init__.py
│   └── deteccao_pii.py
└── app.py
```

2 ) **Encapsule cada tópico em `sections/deteccao_pii.py`:**

```python
from stnotes import Presentation, SlideSection

class PiiDetectionSection(SlideSection):
    title = "Detecção Visual em Textos e Tabelas"

    def render(self, presentation: Presentation) -> None:
        presentation.subtopic("Classificação por confiança")
        presentation.paragraph("Cada entidade recebe um selo colorido automático.")
```

3 ) **Registre as seções no arquivo principal `app.py`:**

```python
from sections.deteccao_pii import PiiDetectionSection

with Presentation(title="Workshop", assets_dir="assets") as deck:
    deck.add_sections([PiiDetectionSection()])
```

4 ) **Resolvendo caminhos relativos com `AssetManager`:**

Quando `assets_dir` é configurado em `Presentation`, você passa apenas o nome do arquivo (`"discovery_cover.png"`). Se precisar validar ou listar imagens fora da fachada, use `AssetManager.from_file(__file__, "assets")`.

<div align="center">
  <img width="880" alt="Exemplo de seção modularizada com SlideSection" src="./assets/tutorial/step_04_modularizacao.png" />
</div>

</details>

<br>

-----

<br>

## **Personalização de Tema**
<br>

<details>
  <summary><strong>Ajustando Tipografia, Cores e Comportamento via <code>PresentationTheme</code></strong></summary>

<br>

Por padrão, o `PresentationTheme` utiliza **DM Sans**, fundo `#ffffff`, texto `#000000`, alinhamento à esquerda, títulos sem negrito (`400`) e limpeza da barra superior do Streamlit (`clean_chrome=True`). Você pode sobrescrever qualquer propriedade:

```python
from stnotes import Presentation, PresentationTheme

tema_customizado = PresentationTheme(
    font_family="Plus Jakarta Sans",
    google_font_url="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;700&display=swap",
    paragraph_font_size="22px",
    paragraph_max_width="68ch",
    divider_color="#3f7bde",
    topic_dividers=True,
    callout_minimal=False,
    clean_chrome=True,
)
# Ou use um preset pronto: PresentationTheme.editorial() | .compact() | .classic()

with Presentation(title="Minha Apresentação", theme=tema_customizado) as deck:
    deck.topic("Tema Personalizado")
    deck.paragraph(
        "Exemplo combinando Plus Jakarta Sans, divisores azuis nos tópicos e "
        "callout clássico com borda lateral destacada."
    )
    deck.callout(
        "Todos os parâmetros visuais ficam centralizados em PresentationTheme.",
        title="Configuração única",
        variant="info",
    )
```

| Atributo de `PresentationTheme` | Padrão | Efeito visual |
|---|---|---|
| `font_family` | `"DM Sans"` | Fonte principal carregada via `google_font_url`. |
| `accent_colors` | `("#3f7bde", "#579568", "#e19b4d", "#8461f0")` | Paleta alternada automaticamente nos ícones de kicker. |
| `cover_title_font_size` | `"76px"` | Tamanho do título principal na capa. |
| `topic_font_size` | `"54px"` | Tamanho dos títulos de tópico (`H1`). |
| `paragraph_font_size` | `"24px"` | Tamanho base do texto corrido e cards. |
| `paragraph_max_width` | `"62ch"` | Limita a largura da linha para leitura confortável. |
| `table_font_size` | `"18px"` | Tamanho da fonte das tabelas HTML. |
| `code_font_size` | `"16px"` | Tamanho da fonte dos blocos de código. |
| `card_border_color` | `"#000000"` | Cor da borda de cards, callouts, tabelas, KPIs e `reveal_card`. |
| `topic_dividers` | `False` | Adiciona divisores horizontais acima e abaixo de cada tópico. |
| `callout_minimal` | `True` | Usa card branco com borda `#000000` (`1.5px`) e asterisco colorido em vez de barra lateral. |
| `table_rounded` | `True` | Renderiza tabela editorial com bordas arredondadas `#000000` (`12px`) em vez de tabela aberta. |
| `clean_chrome` | `True` | Oculta toolbar, botão Deploy e rodapé padrão do Streamlit. |
| `default_media_vertical_align` | `"top"` | Alinhamento vertical padrão da mídia (`"top"`, `"center"`, `"bottom"`) em `cover` e `split_slide`. |

<div align="center">
  <img width="880" alt="Tema customizado com Plus Jakarta Sans e divisores" src="./assets/tutorial/step_05_tema.png" />
</div>

</details>
