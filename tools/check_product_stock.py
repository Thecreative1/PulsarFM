"""Which published products can't be bought new right now, per guide, through Amazon's Creators API. Read-only.

An alert, not a verdict: the API shows one offer per product (the featured one), so a "used" answer can hide a new offer
and "not accessible" does NOT mean sold out. Confirm on amazon.es before swapping anything (docs/AFILIADOS.md).
Usage: python tools/check_product_stock.py
"""
import json
import sys
import time
import urllib.error

import refresh_product_images as api

RESOURCES = ["offersV2.listings.availability", "offersV2.listings.condition"]


def problem(item):
    """None when the featured offer is new and in stock, else a short reason."""
    if item is None:
        return "API não mostra este produto (não quer dizer esgotado)"
    listings = (item.get("offersV2") or {}).get("listings") or []
    if not listings:
        return "sem ofertas"
    availability = listings[0].get("availability") or {}
    kind, message = availability.get("type"), (availability.get("message") or "").strip()
    if kind not in ("IN_STOCK", "IN_STOCK_SCARCE"):
        return f"{kind}: {message}" if message else str(kind)
    if (listings[0].get("condition") or {}).get("value") != "New":
        return "oferta em destaque em segunda mão"
    return None


def fetch(asins):
    headers = {"Authorization": f"Bearer {api.get_token()}, Version 3.2", "x-marketplace": api.MARKETPLACE}
    found = {}
    for start in range(0, len(asins), 10):
        body = {"itemIds": asins[start:start + 10], "itemIdType": "ASIN", "marketplace": api.MARKETPLACE,
                "partnerTag": api.PARTNER_TAG, "resources": RESOURCES}
        for attempt in range(6):
            try:
                result = api.post(api.API_URL, body, headers)
                break
            except urllib.error.HTTPError as error:
                if error.code != 429:
                    sys.exit(f"Creators API answered HTTP {error.code}.")
                time.sleep(5 * (attempt + 1))
        else:
            sys.exit("Creators API kept throttling; try again later.")
        found.update({item["asin"]: item for item in (result.get("itemsResult") or {}).get("items", [])})
        time.sleep(2)
    return found


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    read = lambda name: json.loads((api.ROOT / "data" / name).read_text(encoding="utf-8"))
    products = {p["id"]: p for p in read("affiliates.json")["products"] if p.get("status") == "published" and p.get("asin")}
    found = fetch(sorted({p["asin"] for p in products.values()}))
    for guide in read("recommendations.json")["articles"]:
        picks = {pick["productId"] for pick in guide["quickPicks"]}
        rows = [(pid, problem(found.get(products[pid]["asin"]))) for pid in guide["productIds"]]
        bad = [(pid, why) for pid, why in rows if why]
        print(f"\n{guide['slug']}: {len(rows) - len(bad)} de {len(rows)} confirmados")
        for pid, why in bad:
            print(f"  {'* ' if pid in picks else '  '}{products[pid]['name']} ({products[pid]['asin']}): {why}")
    print("\n* = está nas Escolhas rápidas do guia")


if __name__ == "__main__":
    main()
