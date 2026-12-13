# Afiliados na PulsarFM (Amazon.es)

## Estado e integração

A secção `/recomendacoes/` é monetizada pelo Programa de Afiliados da Amazon.es, com o tracking ID **`pulsarfm-21`**. É o ID legado do mercado PT e nunca deve ser substituído. O mercado ES usa **pulsarfmes-21**, confirmado pelo dono em 12/10/2026. A configuração central está em `data/affiliate-markets.json`; `tools/market_config.py` valida o mercado e os IDs. Não aplicar um ID aos links do outro mercado.

O catálogo PT atual tem 75 produtos em 13 guias, todos com `linkType: "affiliate"` e `merchant: "amazon-es"`. Cada guia cobre várias gamas de preço (económico, médio, premium). Cada ASIN foi confirmado na Amazon.es a 06/10/2026: o produto existe, está em stock e tem botão de compra, sem ser apenas em segunda mão. Os modelos que existiam antes e não estavam disponíveis na Amazon.es foram substituídos:

| Antes | Agora | Motivo |
| --- | --- | --- |
| JBL Tune 770NC | Soundcore Space One | Só em revendedores externos |
| Marshall Emberton II | Marshall Emberton III | Revendedor externo, envio lento; o III é o modelo atual |
| Sony HT-SF150 | Samsung HW-B400F | Só em segunda mão |
| LG S40T | Samsung HW-B46CF | Só em segunda mão |
| HyperX QuadCast 2 | Samson Q2U | Só em segunda mão |
| Fonestar Bluetooth 2 em 1 | UGREEN Bluetooth 2 em 1 | Indisponível |
| Trust GXT 260 | New Bee suporte de auscultadores | Não está à venda na Amazon.es |

Não mostramos preços: mudam constantemente e não há integração automática (PA-API). O CTA é «Ver preço na Amazon». Não apresentamos produtos como testes da redação.

**Imagens:** desde 04/12/2026 os cartões mostram a fotografia do produto vinda da Amazon, só pelos endereços que a Creators API devolve e servida pelos servidores da Amazon (`m.media-amazon.com`). Nunca descarregar, copiar, recortar nem filtrar fotografias da Amazon. Um produto sem fotografia da API fica com a ilustração animada da categoria (`img/gear/*.svg`, mapeada em `categoryImages` pelo campo `category`). Como e porquê em «Fotografias dos produtos», mais abaixo.

O site continua estático e compatível com GitHub Pages. O HTML é gerado antes da publicação: conteúdo, links e divulgação existem sem JavaScript.

## Ficheiros

| Ficheiro | Função |
| --- | --- |
| `index.html` | Entrada discreta no rodapé e texto PT/EN |
| `privacidade.html` | Divulgação de afiliados da Amazon e explicação do evento |
| `sitemap.xml` | Inclui a secção e os seis guias |
| `data/affiliates.json` | Lojas (`amazon-es`) e catálogo central de produtos |
| `data/recommendations.json` | Conteúdo e produtos selecionados para cada guia |
| `templates/product.json`, `templates/article.json` | Modelos completos para um produto e um guia novos (ver "Criar um guia novo") |
| `tools/gen_gear_art.py`, `tools/gear_wire.py` | Geram as ilustrações em wireframe de `img/gear/` e `img/gear-editorial.svg` |
| `templates/recommendations/page.html` | Estrutura comum das páginas e controlos de consentimento |
| `templates/recommendations/article.html` | Template editorial reutilizável |
| `templates/recommendations/product.html` | Componente de recomendação com imagem, descrição, preço opcional e CTA |
| `templates/recommendations/disclosure.html` | Divulgação de afiliados reutilizável (a frase da Amazon entra automaticamente) |
| `assets/recommendations.css` | Estilos responsivos isolados das páginas da rádio |
| `assets/affiliate-analytics.js` | Consentimento, evento `affiliate_click`, fallback de imagem e validade de preços |
| `img/gear-editorial.svg` | Ilustração do topo do hub (e reserva se faltar a da categoria) |
| `img/gear/*.svg` | Ilustrações néon animadas por categoria: cartões de produto e lista do hub |
| `tools/gen_recommendations.py` | Validação e geração das sete páginas estáticas e sitemap |
| `tools/refresh_product_images.py` | Pede à Creators API os endereços das fotografias e escreve `data/product-images.json` (corre todos os dias no GitHub) |
| `tools/product_stage.py` | Monta o «palco» do cartão com fotografia, etiquetas e código, para PT e ES |
| `data/product-images.json` | Endereço e tamanho da fotografia de cada ASIN. Gerado, não editar |
| `data/product-anchors.json` | Para onde aponta cada etiqueta na fotografia (produto + coluna da tabela) |
| `data/product-specs.es.json` | Espanhol das colunas e células das tabelas comparativas, para as etiquetas ES |
| `assets/site-stats.js` | Contador sem cookies (GoatCounter): visitas e cliques para a Amazon |
| `tools/check_product_stock.py` | Lista por guia os produtos que a API não dá como novos e em stock. Só lê |
| `tests/test_amazon_links.py`, `tests/site-stats.test.cjs` | Todos os links Amazon publicados têm ID e medição; regras do contador |
| `assets/product-stage.js` | Animação do palco: ligar, flash, scanner com o rato, inclinação |
| `.github/workflows/refresh-product-images.yml` | Atualização diária das fotografias (precisa dos secrets da Amazon) |
| `tools/import_awin_feed.py` | Adaptador CSV da Awin (inativo, ver abaixo) |
| `tools/preview_recommendations.py` | Demonstração local com produto fictício e analytics simulado |
| `tests/test_affiliates.py`, `tests/affiliate-analytics.test.cjs` | Validação de links, HTML, importação e tracking |
| `recomendacoes/index.html`, `recomendacoes/*/index.html` | HTML gerado, a incluir no commit; não editar diretamente |
| `docs/PRODUCT.md`, `docs/DESIGN.md`, `docs/VOZ.md` | Marca, design e voz editorial |

## Estrutura de um produto

Em `data/affiliates.json`, dentro de `products`:

```json
{
  "id": "sony-wh-ch520",
  "status": "published",
  "linkType": "affiliate",
  "merchant": "amazon-es",
  "asin": "B0BTJD6LCL",
  "name": "Sony WH-CH520",
  "category": "Auscultadores",
  "description": "Texto editorial: para quem serve, porque foi escolhido, principal limitação.",
  "bestFor": "Primeira compra sem fios, uso casual em casa",
  "pros": ["Leves", "Até 50 h de autonomia segundo a Sony"],
  "cons": ["Sem cancelamento de ruído"],
  "price": null,
  "source": { "type": "manual", "checkedAt": "2026-10-06", "referenceUrl": "https://www.amazon.es/dp/B0BTJD6LCL/" }
}
```

- **O link não se escreve à mão.** O gerador constrói `https://www.amazon.es/dp/<ASIN>/?tag=pulsarfm-21` a partir de `asin` e do `trackingId` da loja `amazon-es`. Um ASIN inválido ou outro tracking ID faz a geração falhar.
- `category` é obrigatória e vai para o evento GA4 (`product_category`).
- `bestFor`, `pros` e `cons` ficam **só nos dados**, para escolhas editoriais e futuras trocas. Não aparecem na página. A justificação visível está em `description`.
- `price` fica `null`. O suporte a preço datado continua no gerador (desaparece após sete dias), mas não deve ser usado sem uma fonte automática.

## Adicionar ou trocar um produto

1. Na Amazon.es, confirmar o modelo exato, a cor, o stock e o vendedor. Rejeitar ofertas só em segunda mão («Segunda mano») e preferir produtos vendidos ou enviados pela Amazon ou pela loja oficial da marca.
2. Copiar `templates/product.json` para `products`, com um `id` único (minúsculas, números, hífen) e o ASIN da página `/dp/<ASIN>`.
3. Escrever `description` segundo `docs/VOZ.md`: factos com a fonte («segundo a Sony»), sem preços, descontos, «testámos» ou superlativos de folheto.
4. Mudar `status` para `published` e acrescentar o ID a `productIds` do artigo em `data/recommendations.json` (a ordem do array é a ordem dos cartões). Rever etiquetas, tabela comparativa e FAQ que mencionem o produto antigo.
5. Atualizar `updatedAt` do artigo e da secção e executar:

   ```powershell
   python tools/gen_recommendations.py
   ```

6. Fotografia: correr `python tools/refresh_product_images.py` e depois `python tools/build_site.py`. Se o produto ganhou fotografia, marcar os alvos das etiquetas em `data/product-anchors.json` (ver «Fotografias dos produtos»). Uma célula nova da tabela comparativa precisa da tradução em `data/product-specs.es.json`, senão a geração ES falha.

Um produto em rascunho não aparece no HTML. Referências a IDs inexistentes fazem a geração falhar, em vez de desaparecerem em silêncio.

Os links de afiliado têm `target="_blank"`, `rel="sponsored nofollow noopener noreferrer"` e indicação acessível de link de afiliado em nova aba. A divulgação é automática nos artigos com links de afiliado: uma nota curta («Contém links de afiliado») na linha da data, no topo e antes do primeiro link, que leva à caixa completa no fim do artigo (`#divulgacao`), com a frase exigida pelo programa: «Como Afiliado da Amazon, a PulsarFM recebe por compras elegíveis.» A nota do topo não deve ser removida: a divulgação tem de ser visível antes dos links. Não há componente de loja, carrinho, urgência artificial nem preços riscados. Evitar CTAs como «Comprar já», «Melhor preço» ou «Mais barato».

## Links no texto de um artigo

Dentro de uma entrada de `sections`, usar referências ao mesmo catálogo:

```json
"productLinks": [
  { "productId": "sony-wh-ch720n", "label": "Ver os Sony WH-CH720N na Amazon" }
]
```

O gerador renderiza os links em parágrafos do artigo e aplica os mesmos atributos, tracking e divulgação. Os parágrafos são texto simples e escapado, não HTML livre.

## Etiquetas, tabela comparativa e FAQ

Campos opcionais de cada artigo em `data/recommendations.json` (texto simples, sempre escapado):

```json
"badges": { "sony-wh-ch520": "Económico" },
"comparison": {
  "heading": "Comparação rápida",
  "caption": "Descrição da tabela para leitores de ecrã",
  "columns": ["Modelo", "Formato", "..."],
  "rows": [["Sony WH-CH520", "On-ear", "..."]],
  "note": "Valores indicados pelos fabricantes."
},
"faq": [{ "q": "Pergunta?", "a": "Resposta." }]
```

`badges` só aceita IDs presentes em `productIds` do mesmo artigo; cada linha de `rows` tem de ter uma célula por coluna (a primeira é o cabeçalho da linha). A FAQ gera a secção visível e o JSON-LD `FAQPage` a partir do mesmo texto. As etiquetas indicam a gama (Económico, Gama média, Premium), nunca valores em euros.

## SEO e conversão (campos do artigo)

| Campo | Para quê |
| --- | --- |
| `navIcon`, `illustration` | Emoji do botão na barra de categorias e ilustração néon (`/img/gear/*.svg`) mostrada ao lado do guia na lista do hub. |
| `navLabel` | Nome curto do guia na barra de categorias por baixo do cabeçalho (todas as páginas ligam a todos os guias). Sem ele usa-se `category`. |
| `seoTitle` | `<title>` e `og:title` pensados para pesquisa ("Melhores … 2026"), com pt-PT e pt-BR (caixa de som, toca-discos, barra de som, fones). O H1 continua a ser `title`. |
| `metaDescription` | Meta description com 140–155 caracteres, a nomear 2–4 modelos. Sem ela usa-se `summary`. |
| `publishedAt` | Data de publicação para o JSON-LD `Article` (`updatedAt` é a `dateModified`). |
| `related` | Os dois guias de "Mais para a tua próxima sessão", escolhidos por tema. Um slug inexistente falha a geração. Garantir que todos os guias recebem pelo menos um link. |
| `quickPicks` | Caixa "Escolhas rápidas" logo após a divulgação: `[{ "label": "Económico", "productId": "…", "note": "Frase curta." }]`. O produto tem de estar em `productIds`. Cada escolha liga ao cartão (`#product-<id>`) e à Amazon (posição GA4 `quick-N`). |
| `faq[].productIds` | Produtos de que a resposta fala (têm de estar em `productIds` do guia). Aparecem por baixo da resposta como "Na Amazon: …" (posição GA4 `faq-N-M`). O JSON-LD `FAQPage` fica só com o texto. |
| `comparison.rowProducts` | Um ID de produto (ou `null`) por linha da tabela: põe "Ver na Amazon" por baixo do nome do modelo (posição `table-N`). |

O gerador acrescenta automaticamente o JSON-LD `BreadcrumbList`, `Article` e `ItemList` (produtos) a cada guia, e `BreadcrumbList` + `ItemList` (guias) ao hub, além do `FAQPage` já existente. Não usamos `Product` com ofertas: sem preço nem avaliações, seria marcação inválida.

As páginas de género também levam aos guias pela caixa GEAR (`GEAR` em `tools/gen_genre_pages.py`). Desde 06/10/2026, a página Pop liga a Tecnologia e acessórios.

## Criar um guia novo (passo a passo)

O gerador garante o aspeto: um guia sem ícone, ilustração, título SEO, relacionados ou escolhas rápidas **não gera**, e o erro diz o que falta. A ordem abaixo evita voltas atrás.

1. **Escolher o tema e o `slug`.** Um guia por necessidade real ("melhores-microfones", não "microfones-baratos-e-bons"). Slug em minúsculas com hífens; é o URL `/recomendacoes/<slug>/` e não deve mudar depois de publicado.
2. **Escolher 3 a 7 produtos na Amazon.es**, de gamas diferentes (económico, médio, premium), seguindo "Adicionar ou trocar um produto". Todos com a mesma `category` de produto.
3. **Ilustração da categoria.** Se a `category` dos produtos for nova, criar a ilustração (ver "Ilustração nova" abaixo) e registá-la em `categoryImages` no `data/affiliates.json`:

   ```json
   "Microfones": { "src": "/img/gear/microfones.svg", "alt": "Ilustração em wireframe azul de um microfone num suporte de mesa" }
   ```

   Se os produtos forem de uma categoria que já existe, reutiliza-se a ilustração dela.
4. **Copiar `templates/article.json`** para o fim de `articles` em `data/recommendations.json` e preencher:

   | Campo | Regra |
   | --- | --- |
   | `category` | Etiqueta curta da secção, acima do título ("Escuta pessoal", "Ritual do vinil"). |
   | `navLabel` | Nome no botão da barra de categorias, no máximo 20 caracteres. Com 7 ou mais guias a barra desliza no desktop pequeno: manter curto. |
   | `navIcon` | Um emoji, como os filtros da rádio (🎧 🔊 📺 💿 🎙️ 🔌). Não repetir um que já exista. |
   | `illustration` | A ilustração do guia em `/img/gear/*.svg` (normalmente a mesma da categoria dos produtos). Aparece ao lado do guia no hub. |
   | `title` / `seoTitle` | `title` é o H1, editorial. `seoTitle` é o `<title>`: começa pelo termo de pesquisa ("Melhores … 2026") e mistura pt-PT e pt-BR. |
   | `summary` / `metaDescription` | `summary` aparece no hub. `metaDescription` (máx. 160, ideal 140–155) nomeia 2–4 modelos. |
   | `publishedAt` / `updatedAt` | Data de hoje nos dois; depois só `updatedAt` muda. |
   | `sections` | 2–4 secções com critérios de escolha, na voz do `docs/VOZ.md`. 1–2 `productLinks` no texto, não mais. |
   | `productIds`, `badges` | Ordem = ordem dos cartões (do económico ao premium). Etiquetas por gama, nunca em euros. |
   | `quickPicks` | 3–4 escolhas (Económico / Gama média / Premium ou por uso), frase curta cada. |
   | `comparison` + `rowProducts` | Tabela com uma linha por produto e o ID de cada linha em `rowProducts`. |
   | `faq` | 3–5 perguntas com a formulação de pesquisa; respostas úteis primeiro. |
   | `related` | 2 guias próximos do tema. |

5. **Ligar o guia novo aos outros.** Acrescentar o slug novo ao `related` de pelo menos um guia existente (o gerador falha se um guia ficar sem ligações). A barra de categorias, a lista do hub e o sitemap atualizam-se sozinhos.
6. **Opcional:** apontar uma página de género para o guia (dicionário `GEAR` em `tools/gen_genre_pages.py`, depois `python tools/gen_genre_pages.py`).
7. **Gerar e testar:**

   ```powershell
   python tools/gen_recommendations.py
   python -m pytest -q tests
   ```

8. **Ver no preview** (`/recomendacoes/` e o guia novo, com `?v=<algo>` para fugir à cache): botão novo na barra, ilustração no hub e nos cartões, escolhas rápidas, tabela com links, FAQ, nota de afiliados no topo e caixa no fim. Confirmar também no telemóvel.

Ao remover ou mudar um slug, remover também o HTML antigo ou preparar o redirecionamento: o gerador não apaga diretórios. E retirar o slug dos `related` dos outros guias.

### Ilustração nova

As ilustrações são geradas, nunca editadas à mão: acrescentar uma cena em `tools/gen_gear_art.py` e correr `python tools/gen_gear_art.py <nome>`, que escreve `img/gear/<nome>.svg` (precisa de `numpy` e `opencv-python`). As regras completas estão em `docs/DESIGN.md` ("Creating a new illustration"); em resumo: um objeto genérico, nunca a cópia de um produto real, com a paleta azul do gerador e uma ou duas zonas a pulsar. Ver o SVG sozinho no browser antes de o usar, em grande e a 150 px: se o objeto não se reconhece à primeira (uma coluna que parece uma cara, fichas que parecem uma tesoura), redesenhar.

## Reforçar um guia existente (passo a passo)

Método usado a 13/12/2026 nos guias de soundbars, auscultadores para TV e colunas para PC.

1. **Pesquisas reais.** No Search Console, filtrar pela página (PT e ES), 3 meses, e apontar cliques, impressões e posição. São o ponto de partida para comparar 4 a 6 semanas depois. Distinguir no texto da proposta o que vem de pesquisas e o que é escolha editorial.
2. **Stock.** `python tools/check_product_stock.py`. Para procurar candidatos, usar a operação `searchItems` da Creators API (mesmo endereço de `getItems`, com `keywords`). O `getItems` aceita no máximo 10 ASIN por pedido; com 11 ou mais responde 400. Esperar cerca de 2 segundos entre pedidos, senão responde 429.
3. **Escolher.** Se um produto está esgotado ou só em segunda mão, procurar primeiro outro anúncio do mesmo modelo. Preferir vendido pela Amazon ou pela loja oficial da marca. Cada produto deve responder a uma necessidade diferente (espaço, ligação, dois ouvintes), não repetir outro.
4. **Factos.** Confirmar na página, no manual ou na ficha do fabricante. Vários sites bloqueiam leitura automática (403 ou 429): nesse caso usar a ficha da Amazon e dizê-lo ao dono. Erros fáceis de cometer: um cabo USB que só dá energia, watts de pico em vez de RMS, cabos e carregadores que não vêm na caixa, HDMI sem ARC.
5. **Escrever PT e ES ao mesmo tempo.** Mesmos produtos e ordem, mesmas escolhas rápidas, mesmo número de secções e de FAQs; `listingCheckedAt` ES igual a `checkedAt` PT; `metaDescription` até 160 caracteres. A introdução responde logo à pergunta. Ver antes em `docs/VOZ.md` as piadas já usadas, e acrescentar as novas no fim.
6. **Tabela e fotografias.** As três primeiras colunas técnicas viram etiquetas na fotografia e precisam de alvos em `data/product-anchors.json`. Textos novos das células precisam de tradução em `data/product-specs.es.json`. Se o número total de produtos mudar, atualizar `tests/test_spain.py`, este documento e o `CLAUDE.md`.
7. **Pré-visualizar sem tocar nos ficheiros reais.** Extrair `git archive HEAD` para uma pasta temporária, aplicar lá as mudanças com um script, correr `refresh_product_images.py`, `build_site.py` e os testes, e copiar as duas páginas para `proto/`. Ver em desktop e telemóvel.
8. **Aplicar só depois do sim do dono**, com o mesmo script, e confirmar que as páginas geradas são iguais às da pré-visualização. Apagar `proto/`. Atualizar a documentação.
9. **Publicar só depois de um segundo sim.** O deploy do GitHub Pages demorou entre 2 e 7 minutos. Confirmar que a página no ar é igual à do projeto e só então correr `python tools/indexnow.py`: a 13/12/2026 correu cedo demais e teve de ser repetido.

Não voltar a mexer no guia até à medição, salvo se um produto esgotar.

## Analytics

Com consentimento de análise (chave `pulsarfm-consent`, a mesma da homepage), cada clique num link de afiliado envia ao GA4 existente (`G-YRD1BYXB78`) o evento `affiliate_click`:

| Parâmetro | Exemplo |
| --- | --- |
| `affiliate_platform` | `amazon` |
| `tracking_id` | `pulsarfm-21` |
| `product_name` | `Sony WH-CH520` |
| `product_category` | `Auscultadores` |
| `page_path` | `/recomendacoes/melhores-auscultadores/` (sem query string) |
| `destination_url` | `https://www.amazon.es/dp/B0BTJD6LCL/?tag=pulsarfm-21` |
| `position` | `recommendation-1` (cartão) ou `inline-3-1` (link no texto) |

Sem consentimento não há evento: o link abre na mesma. Não existe nenhum script da Amazon. O contador sem cookies está descrito em «GoatCounter».

### Validar no GA4

1. Abrir um guia com `?affiliate_debug=1` no endereço.
2. Aceitar analytics no banner ou em «Preferências de cookies».
3. Clicar num link. Na consola aparece `[PulsarFM] affiliate_click`. Para inspecionar a fila:

   ```javascript
   (window.dataLayer || []).filter(item => item[0] === 'event' && item[1] === 'affiliate_click')
   ```

4. No GA4, abrir **Administração → Apresentação de dados → DebugView**. O parâmetro da URL ativa `debug_mode` apenas para os eventos de afiliado dessa visita.
5. Para usar os parâmetros em relatórios, registá-los como dimensões personalizadas de âmbito Evento em **Definições personalizadas**.
6. Recusar nas preferências e clicar outra vez: não deve haver novo evento.

O evento mede cliques; as vendas e comissões são confirmadas no painel de Afiliados da Amazon (relatórios por tracking ID `pulsarfm-21`).

## Testes

```powershell
python -m pytest -q tests
node --test tests/affiliate-analytics.test.cjs tests/site-stats.test.cjs
```

Os testes garantem, entre outras coisas, que todos os links de afiliado das páginas publicadas apontam para `www.amazon.es` com `tag=pulsarfm-21` e mais nenhum parâmetro, que outro tracking ID falha a geração, que `pros`/`cons`/`bestFor` não chegam ao HTML e que o texto «sem comissão» não volta a aparecer.

Pré-visualização do site completo: `python -m http.server 4173 --bind 127.0.0.1`, depois abrir `/recomendacoes/`. Não testar cliques com links reais em massa: geram cliques sem compra na conta de afiliado.

## Suporte Awin (inativo)

O gerador mantém o suporte à rede Awin (deep links `cread.php`, links `pclick.php`/`tidd.ly` e o importador de feeds `tools/import_awin_feed.py`), coberto pelos testes. Não há lojas Awin no catálogo. Para reativar, acrescentar em `data/affiliates.json` um bloco `"awin": { "publisherId": "..." }` e uma loja com `network: "awin"`, `advertiserId`, `allowedDestinationHosts` e `cta`; o link pronto vai em `affiliateUrl` ou é gerado a partir de `destinationUrl`. A política de privacidade teria de voltar a mencionar a Awin.

## Publicação

As páginas geradas devem acompanhar os dados, assets e templates no commit. Seguir o fluxo habitual do projeto: rever as alterações e fazer push para `main` quando quiseres publicar.

## Edição espanhola (12/10/2026)

26 páginas em /es/: rádio, oito géneros, portal, sete categorias, oito guias e privacidade. A edição espanhola compara 16 produtos já publicados no catálogo PT; não altera ASINs nem o tracking dos 13 guias PT. Os dados e as fontes dos fabricantes ficam em data/recommendations.es.json. A verificação anterior de fichas Amazon permanece datada de 06/10/2026; a consulta automatizada atual foi bloqueada, pelo que stock, vendedor e variante requerem confirmação manual.

Gerar sempre todas as edições com python tools/build_site.py. Validar com python tools/check_site.py, node tools/check-js.cjs, python -m pytest -q tests e node --test tests/affiliate-analytics.test.cjs.

GA4 mantém G-YRD1BYXB78 e pulsarfm-consent. affiliate_click inclui market, language, article_slug, product_id, merchant e link_position, preservando os parâmetros antigos. page_view nos guias recebe market, language, article_slug, content_category e page_kind após consentimento. Há um único emissor de affiliate_click. Cliques não são pedidos ou comissões.

A frase espanhola exigida por Amazon está visível no portal, nos guias e na política. Cada artigo anuncia publicidade antes dos links. Sem um ID validado, o gerador oferece apenas links diretos, sem copiar o ID PT.

Fluxo manual GA4: registar as dimensões de âmbito Evento (market, language, article_slug, product_id, merchant, link_position, content_category, page_kind). Usar País e Sessão: origem/meio/canal para país e tráfego orgânico; filtrar /es/ e google / organic. Agrupar page_view por artigos/categorias e affiliate_click por artigo/produto/posição. O país vem do GA4, não de geolocalização adicional. Validar a configuração real no DebugView com consentimento; os testes locais bloqueiam pedidos GA4. Consultar pedidos e comissões no relatório Amazon por pulsarfmes-21 ou pulsarfm-21.


## Estrutura espanhola alinhada com PT (12/10/2026)

A edição ES tem 13 guias principais na mesma ordem dos 13 guias PT, 75 produtos localizados e dois guias complementares. O menu liga diretamente aos guias. As 13 categorias incluem as sete rotas originais preservadas. Alterações à seleção portuguesa exigem adaptar o guia ES correspondente; o gerador valida ordem, produtos, ilustração, ícone, escolhas rápidas e cobertura da comparação. Ver docs/CONVERSAO-ESTRUTURA-ES.md.

## Verificação pela Creators API (04/12/2026)

Desde 04/12/2026 há acesso à Amazon Creators API (credencial v3.2, Europa). As chaves ficam nas variáveis de ambiente do utilizador do Windows (`AMAZON_CREDENTIAL_ID`, `AMAZON_CREDENTIAL_SECRET`, `AMAZON_CREDENTIAL_VERSION`), nunca no repositório. A API dá dados de produto (título, disponibilidade, vendedor, imagens); não dá cliques nem vendas, que só existem no painel do Associates.

«ItemNotAccessible» não quer dizer que o produto acabou: na verificação de 04/12/2026, os 9 ASIN com essa resposta estavam todos em stock na amazon.es. Confirmar sempre no site antes de trocar. Quando a listagem desaparece, procurar primeiro o mesmo modelo noutra cor ou noutro vendedor, o que mantém o texto.

Trocas de 04/12/2026: Bose TV Speaker → Bose TV Speaker (2nd Gen); AirPods 4 → AirPods 5; Soundcore Liberty 4 NC → Liberty 5; JBL Spinner BT → Pro-Ject E1.2 BT; Scarlett Solo (só em segunda mão) → Scarlett Solo Studio; nova listagem do mesmo modelo para Sony HT-S40R, Sony WH-CH520, JBL Flip 7 e BOYA BY-M1. O Sony PS-LX3BT ficou, com envio em 1 a 2 meses: rever na próxima verificação.

Trocas de 13/12/2026, só no guia de soundbars: saíram Samsung HW-B46CF e Sonos Beam (Gen 2) (esgotadas), Sony HT-S40R (só com data futura) e Samsung HW-B400F (a API não a mostra; pode continuar à venda). Entraram TCL S45HE, Hisense HS2100, LG DS60TR, Sony BRAVIA Theatre Bar 5 e Sonos Arc Ultra, todas novas, em stock e vendidas pela Amazon nesse dia, segundo a API. As larguras vêm dos anúncios das marcas. Ao trocar uma barra, rever a secção «Que soundbar para o tamanho da tua TV?», que cita modelos e centímetros.

Trocas de 13/12/2026 no guia de auscultadores para TV: saíram Philips SHC5200, Energy Sistem SoundReel, Sennheiser RS 120-W e Avantree Ensemble (a API não os mostra; podem continuar à venda). Entraram Aiwa WHF-880 e Sennheiser RS 255 (vendidos pela Amazon), Avantree HT5009 Plus e Energy Sistem SoundTwin TV Combo (lojas oficiais das marcas), todos novos e em stock nesse dia, segundo a API. O Sennheiser RS 5200 ficou, mas a API também não o mostra: confirmar no site. Características da Aiwa, Avantree e Energy Sistem tiradas sobretudo da ficha da Amazon. O RS 255 é o único da lista com HDMI ARC: se sair, rever a introdução, a lista de saídas e as FAQs, PT e ES.

Trocas de 13/12/2026 no guia de colunas para PC: saiu o Logitech Z407 (esgotado) e o Creative Pebble X deu lugar ao Pebble X Plus, com subwoofer (o X continua à venda). Entraram também a barra Creative Stage Air V2 e o Logitech G560. O Logitech Z150 passou para outra listagem do mesmo modelo (B00EUUXBEI, branco, vendido pela Amazon), porque a anterior destacava segunda mão. Os 9 produtos estavam novos e em stock nesse dia, segundo a API. A coluna «Alimentação» diz se precisam de tomada; as Pebble Plus só recebem energia por USB, o som entra por jack. Ao trocar um modelo, rever a secção «Que colunas cabem na tua secretária?», que cita centímetros.

## Fotografias dos produtos (04/12/2026)

Os cartões dos guias PT e ES mostram a fotografia real do produto num «palco» néon: o ecrã com a fotografia flutua em 3D sobre o chão Tron, ao lado o código com os dados do produto, e três etiquetas com características que apontam para a peça certa (a ligação HDMI para a ponta da barra, o subwoofer para o subwoofer). Desenho e animação em `docs/DESIGN.md`, «Product photo stage».

**Regras da Amazon, não negociáveis:**

- A fotografia vem **só** do endereço devolvido pela Creators API (`images.primary.large`) e é servida pelos servidores da Amazon (`m.media-amazon.com`). Nunca descarregar, copiar ou alojar no site.
- Mostrada tal como vem: sem recortar, sem filtros, sem remover o fundo branco. A fotografia fica dentro do ecrã branco com margem (`object-fit: contain`).
- Os endereços mudam, por isso são atualizados todos os dias pelo GitHub Action `.github/workflows/refresh-product-images.yml`. Só faz commit quando um endereço mudou. Se a API falhar, nada muda e ficam as fotografias da véspera.
- A decisão de as linhas das etiquetas entrarem na fotografia foi do dono (04/12/2026). Se a Amazon alguma vez reclamar, basta parar as linhas na borda: em `assets/product-stage.js`, desenhar só até ao ponto `E` (entrada no ecrã) em vez de `A`.
- A política de privacidade (PT e ES) diz que o browser descarrega as fotografias dos servidores da Amazon. Manter verdadeiro.

**Configurar o GitHub Action (uma vez):** no repositório, Settings > Secrets and variables > Actions, criar `AMAZON_CREDENTIAL_ID` e `AMAZON_CREDENTIAL_SECRET` com os valores da Creators API. Testar em Actions > Refresh product photos > Run workflow.

**Dados das etiquetas, sempre reais:** as etiquetas e o código vêm da linha do produto na tabela comparativa do guia PT (`comparison.rows` em `data/recommendations.json`; as colunas «Modelo», «Ideal para», «Para quem», «Quando faz falta» e «Confirma antes» não entram). O ES traduz as mesmas células com `data/product-specs.es.json`. O guia de presentes não tem colunas técnicas, por isso os cartões mostram fotografia e código, sem etiquetas.

**Alvos das linhas** (`data/product-anchors.json`): por produto e por coluna, `[x, y]` em frações da fotografia (0,0 = canto superior esquerdo). Escolhidos a olho sobre cada fotografia. Para marcar um produto novo, abrir a fotografia, imaginar uma grelha de 10×10 e escolher a peça que a etiqueta descreve (ligações: onde ficam as entradas ou o cabo; subwoofer: o subwoofer; formato: a concha ou o auricular). Preferir pontos do lado de onde a linha vem, para não atravessar o produto. Se a Amazon mudar a fotografia principal, rever os pontos. Um teste falha se uma etiqueta ficar sem alvo.

**Produtos sem fotografia:** a 04/12/2026, 64 de 73 tinham fotografia. Os 9 com «ItemNotAccessible» na API (Samsung HW-B400F, Sony WF-C710N, Samsung Galaxy Buds3, Sony WF-1000XM5, Philips SHC5200, Energy Sistem SoundReel, Sennheiser RS 120-W, Avantree Ensemble, Sennheiser RS 5200) ficam com a ilustração. Decisão do dono (04/12/2026): não trocar o ASIN só para ter fotografia. As únicas listagens do mesmo modelo acessíveis pela API eram de vendedores terceiros, com pouco stock ou anúncio vazio, e um link pior não compensa uma foto. A 13/12/2026 são 4 de 75 (Sony WF-C710N, Samsung Galaxy Buds3, Sony WF-1000XM5 e Sennheiser RS 5200): os outros saíram do catálogo. Se passarem a ser acessíveis, aparecem sozinhos na atualização seguinte, mas precisam de alvos.

## GoatCounter (contagem sem cookies, 13/12/2026)

`assets/site-stats.js` conta visitas e cliques para a Amazon sem cookies. O GA4 continua igual e só mede quem aceita. Quem recusa no banner não é contado em nenhum dos dois.

- Painel: `https://pulsarfm.goatcounter.com`, com a mesma sessão da OndeCortar e do Mundo Dela. Os dados são separados e o painel é privado.
- O código em `GOATCOUNTER_CODE` é `pulsarfm`. Nunca usar o de outro projeto. Vazio desliga tudo.
- As duas políticas de privacidade descrevem o que o GoatCounter recolhe. Se mudares as opções de recolha no painel, muda também `privacidade.html` e `render_privacy()` em `tools/gen_spain.py`. Um teste falha se o contador estiver ligado e as políticas não o mencionarem.
- Ao alterar o ficheiro, mudar o `?v=` em `index.html`, `templates/recommendations/page.html` e `tools/gen_genre_pages.py`, e correr `python tools/build_site.py`.
- Em `localhost` não conta nada.
- **Bloqueadores de anúncios travam o GoatCounter.** No Chrome do dono está bloqueado (13/12/2026): as visitas dele não aparecem, e as de outros leitores com bloqueador também não. Os números são um mínimo.
- Testar depois de publicar: abrir um guia num telemóvel ou browser sem bloqueador, carregar num link Amazon e ver o painel. Um browser automático não serve, porque o GoatCounter ignora robôs.

Cada clique fica como `amazon/<página>/<posição>/<ASIN>`, por exemplo `amazon/recomendacoes/soundbars/quick-1/B0F1D7Y1YG`. Taxa de cliques de um guia = esses eventos a dividir pelas visitas da página.

## Ler o relatório da Amazon

O painel esconde valores baixos: dois períodos seguidos podem mostrar 0 e o conjunto mostrar cliques. Para o PulsarFM, usar intervalos até 90 dias, com os dois IDs marcados. Não concluir «zero cliques» a partir de 30 dias.

## Verificar stock

`python tools/check_product_stock.py` lista, por guia, o que a API não dá como novo e em stock, e marca com `*` o que está nas Escolhas rápidas. É um alerta: confirmar na amazon.es antes de trocar. Só lê.
