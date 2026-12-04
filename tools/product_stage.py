"""Product photo stage for the guide cards (PT and ES). Rules in docs/DESIGN.md, "Product photo stage".

A card gets the stage when Amazon's API gave its product a photo (data/product-images.json, refreshed daily by
tools/refresh_product_images.py). Otherwise it keeps our wireframe art.

- Photo: shown as Amazon serves it, from Amazon's server, never cropped, filtered or recoloured.
- Callouts and the typed code: real manufacturer data, the product's row in a guide's comparison table
  (data/recommendations.json). Spanish pages translate the cells with data/product-specs.es.json.
- Lines: each callout points at its part of the product, using data/product-anchors.json (per product, per column).
  A callout without an anchor is shown without a line.
"""
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
IMAGE_HOST = "m.media-amazon.com"
# Columns that name the product or say who it suits: not specs.
NOT_SPECS = {"Modelo", "Peça", "Acessório", "Presente", "Ideal para", "Para quem", "Quando faz falta", "Confirma antes"}
# Columns whose values speak for themselves; the others are shown as "Column: value".
PLAIN = {"Formato", "Configuração", "Ligações", "Ligação", "Tipo", "Função", "Funcionamento", "Para que serve", "Destaque"}
WORDS = {
    "pt": {"product": "produto", "source": "fonte", "maker": "fabricante", "checked": "verificado", "credit": "Imagem: Amazon.es"},
    "es": {"product": "producto", "source": "fuente", "maker": "fabricante", "checked": "verificado", "credit": "Imagen: Amazon.es"},
}


def esc(value):
    return escape(str(value), quote=True)


def read(name):
    path = ROOT / "data" / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def load():
    """Photos, anchors and Spanish spec words, validated."""
    images = read("product-images.json").get("images", {})
    for asin, image in images.items():
        parts = urlsplit(image["url"])
        if parts.scheme != "https" or parts.hostname != IMAGE_HOST or any(c in image["url"] for c in "\"'<> "):
            raise ValueError(f"Product photo for {asin} must come from https://{IMAGE_HOST}/")
        if not (isinstance(image["width"], int) and isinstance(image["height"], int) and image["width"] > 0 and image["height"] > 0):
            raise ValueError(f"Product photo for {asin} needs its real width and height")
    anchors = read("product-anchors.json").get("products", {})
    for product_id, points in anchors.items():
        for column, point in points.items():
            if not (isinstance(point, list) and len(point) == 2 and all(isinstance(v, (int, float)) and 0 <= v <= 1 for v in point)):
                raise ValueError(f"Anchor {product_id}/{column} must be [x, y] between 0 and 1")
    return {"images": images, "anchors": anchors, "es": read("product-specs.es.json")}


def spec_rows(pt_articles):
    """{(guide slug, product id): [(column, value)]} and {product id: first such list}, from the PT comparison tables."""
    by_guide, by_product = {}, {}
    for article in pt_articles:
        comparison = article.get("comparison") or {}
        columns = comparison.get("columns", [])
        for product_id, row in zip(comparison.get("rowProducts") or [], comparison.get("rows", [])):
            if not product_id:
                continue
            fields = [(columns[i], value) for i, value in enumerate(row)
                      if i > 0 and columns[i] not in NOT_SPECS and value.strip() not in ("", "—", "-")]
            by_guide[(article["slug"], product_id)] = fields
            if fields and product_id not in by_product:
                by_product[product_id] = fields
    return by_guide, by_product


def translate(fields, words):
    """PT comparison cells to Spanish. A missing translation fails the build instead of showing Portuguese."""
    out = []
    for column, value in fields:
        try:
            out.append((column, words["columns"][column], words["values"][value]))
        except KeyError as missing:
            raise ValueError(f"data/product-specs.es.json has no Spanish for {missing} (column {column!r})") from None
    return out


def media(stage, product_id, asin, name, fields, checked, lang="pt", floor=""):
    """The card's image block with the photo stage, or None when the API gave no photo for this product.
    fields: [(pt column, shown column, shown value)]; checked: ISO date the data was checked."""
    image = stage["images"].get(asin)
    if not image:
        return None
    w = WORDS[lang]
    anchors = stage["anchors"].get(product_id, {})
    items = []
    for pt_column, column, value in fields[:3]:
        text = value if pt_column in PLAIN else f"{column}: {value}"
        items.append((text, anchors.get(pt_column)))
    if len(items) == 3:  # the shortest label takes the narrow slot beside the photo
        side = items.pop(min(range(3), key=lambda i: len(items[i][0])))
        items.insert(1, side)
    callouts = "".join(f'<li data-anchor="{a[0]},{a[1]}">{esc(t)}</li>' if a else f'<li>{esc(t)}</li>' for t, a in items)
    lines = [f"$ pulsar --scan {asin}", "{", f'  "{w["product"]}": "{name}",']
    lines += [f'  "{column.lower()}": "{value}",' for _, column, value in fields]
    lines += [f'  "{w["source"]}": "{w["maker"]}",', f'  "{w["checked"]}": "{checked}"', "}", "> sinal ok_" if lang == "pt" else "> señal ok_"]
    code = esc("\n".join(lines)).replace("\n", "&#10;")
    ratio = image["width"] / image["height"]
    return (f'<div class="product-image art-stage has-photo" style="--ar: {image["width"]} / {image["height"]}; --arn: {ratio:.4f}">{floor}'
            f'<div class="tilt"><pre class="code" aria-hidden="true" data-code="{code}"></pre>'
            f'<div class="panel"><div class="vitrine"><img src="{esc(image["url"])}" alt="{esc(name)}" width="{image["width"]}" height="{image["height"]}" '
            f'loading="lazy" decoding="async" referrerpolicy="no-referrer" data-product-image></div></div>'
            + (f'<ul class="specs">{callouts}</ul>' if callouts else "") +
            '</div><svg class="leads" aria-hidden="true"></svg>'
            f'<span class="photo-credit"><span class="src" aria-hidden="true">SRC</span><span class="who">{esc(w["credit"])}</span>'
            '<i class="bars" aria-hidden="true"><b></b><b></b><b></b><b></b></i></span></div>')
