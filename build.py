#!/usr/bin/env python3
"""Build the static site from src/page.html and the scenario pages (src/bank.html, ...).

Writes one page per language for each group in GROUPS (main page at /, /it/, /es/;
scenarios at their localized paths). Each page gets its
own <head> for search engines (title, description, canonical, hreflang, Open Graph,
JSON-LD), and the visible text is pre-rendered into the HTML with a headless browser so
crawlers and link previews see real content. The page script still runs in the browser
and keeps everything interactive.

Usage: python3 build.py     (needs Playwright with Chromium)
"""
import asyncio
import html
import json
import pathlib
import re

from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent
SRC = ROOT / "src" / "page.html"
PUBLIC = ROOT / "public"
SITE = "https://youretfplan.com"
LASTMOD = "2026-11-23"

MAIN = {
    "en": {
        "path": "/",
        "file": PUBLIC / "index.html",
        "title": "ETF Investment Calculator: Monthly Plan vs Bank | Your ETF Plan",
        "description": "ETF investment calculator: see how much to keep for emergencies, how much to invest each month and what you could have in 5 to 25 years compared with a bank account.",
        "og_locale": "en_GB",
        "og_image": "/og-en.png",
        "timezone": "Europe/London",
        "locale": "en-GB",
    },
    "it": {
        "path": "/it/",
        "file": PUBLIC / "it" / "index.html",
        "title": "Simulatore PAC in ETF: quanto investire ogni mese | Your ETF Plan",
        "description": "Simulatore di PAC in ETF: scopri quanto tenere per le emergenze, quanto investire ogni mese e quanto potresti avere tra 5 e 25 anni rispetto al conto in banca.",
        "og_locale": "it_IT",
        "og_image": "/og-it.png",
        "timezone": "Europe/Rome",
        "locale": "it-IT",
    },
    "es": {
        "path": "/es/",
        "file": PUBLIC / "es" / "index.html",
        "title": "Calculadora de inversión en ETF: cuánto invertir cada mes | Your ETF Plan",
        "description": "Calculadora para invertir en ETF: descubre cuánto guardar para emergencias, cuánto invertir cada mes y cuánto podrías tener en 5 a 25 años frente a dejarlo en el banco.",
        "og_locale": "es_ES",
        "og_image": "/og-es.png",
        "timezone": "Europe/Madrid",
        "locale": "es-ES",
    },
}

LOCALE = {
    "en": {"timezone": "Europe/London", "locale": "en-GB", "og_locale": "en_GB", "og_image": "/og-en.png"},
    "it": {"timezone": "Europe/Rome", "locale": "it-IT", "og_locale": "it_IT", "og_image": "/og-it.png"},
    "es": {"timezone": "Europe/Madrid", "locale": "es-ES", "og_locale": "es_ES", "og_image": "/og-es.png"},
}


def scenario(src: str, paths: dict, titles: dict, descriptions: dict) -> dict:
    """A scenario page in three languages, e.g. bank vs ETF."""
    return {
        lang: dict(
            LOCALE[lang],
            path=paths[lang],
            file=PUBLIC / paths[lang].strip("/") / "index.html",
            title=titles[lang],
            description=descriptions[lang],
        )
        for lang in ("en", "it", "es")
    } | {"_src": ROOT / "src" / src}


# Every indexed page group: one source file, one URL per language (linked with hreflang).
GROUPS = {
    "main": MAIN | {"_src": SRC},
    "bank": scenario(
        "bank.html",
        {"en": "/bank-vs-etf/", "it": "/it/banca-vs-etf/", "es": "/es/banco-vs-etf/"},
        {
            "en": "Money in the bank or investing in ETFs? Savings vs ETF calculator | Your ETF Plan",
            "it": "Soldi in banca o investire in ETF? Calcolatore conto deposito vs ETF | Your ETF Plan",
            "es": "¿Dinero en el banco o invertir en ETF? Calculadora depósito vs ETF | Your ETF Plan",
        },
        {
            "en": "Calculator: see what your savings, and what you save each month, become in a current account, a savings deposit or investing in ETFs, in today's money after inflation. Risks, costs and when to keep cash.",
            "it": "Calcolatore: guarda cosa diventano i tuoi risparmi, e quello che metti da parte ogni mese, sul conto corrente, su un conto deposito o investendo in ETF, in euro di oggi. Rischi, costi, tasse e quando tenerli in banca.",
            "es": "Calculadora: mira en qué se convierten tus ahorros, y lo que apartas cada mes, en la cuenta corriente, en un depósito o invirtiendo en ETF, en euros de hoy. Riesgos, costes, impuestos y cuándo dejarlos en el banco.",
        },
    ),
    "buy": scenario(
        "buy.html",
        {"en": "/buy-vs-rent-etf/", "it": "/it/comprare-casa-o-affitto-etf/", "es": "/es/comprar-o-alquilar-etf/"},
        {
            "en": "Buy a home or rent and invest in ETFs? Calculator | Your ETF Plan",
            "it": "Comprare casa o affittare e investire in ETF? Calcolatore | Your ETF Plan",
            "es": "¿Comprar casa o alquilar e invertir en ETF? Calculadora | Your ETF Plan",
        },
        {
            "en": "Calculator: buying a home with a mortgage compared with renting and investing the difference in ETFs. Price-to-rent ratio, break-even year and what each one owns, in today's money.",
            "it": "Calcolatore: comprare casa con il mutuo contro stare in affitto e investire la differenza in ETF. Rapporto prezzo/affitto, anno di pareggio e patrimonio finale in euro di oggi.",
            "es": "Calculadora: comprar casa con hipoteca frente a alquilar e invertir la diferencia en ETF. Relación precio/alquiler, año de equilibrio y patrimonio final en euros de hoy.",
        },
    ),
    "inherit": scenario(
        "inherit.html",
        {"en": "/inheritance-etf/", "it": "/it/eredita-investire-etf/", "es": "/es/herencia-invertir-etf/"},
        {
            "en": "I received an inheritance: keep it, rent it or invest in ETFs? | Your ETF Plan",
            "it": "Ho ricevuto un'eredità: tenerla, affittarla o investire in ETF? | Your ETF Plan",
            "es": "He recibido una herencia: ¿guardarla, alquilarla o invertir en ETF? | Your ETF Plan",
        },
        {
            "en": "Calculator for an inheritance: money left in the bank or invested in ETFs, or a house kept empty, rented out or sold and invested in ETFs. In today's money, with the steps to take first.",
            "it": "Calcolatore per un'eredità: soldi lasciati in banca o investiti in ETF, oppure una casa tenuta vuota, affittata o venduta per investire in ETF. In euro di oggi, con i passi da fare prima e le tasse di successione.",
            "es": "Calculadora para una herencia: dinero en el banco o invertido en ETF, o una casa vacía, alquilada o vendida para invertir en ETF. En euros de hoy, con los pasos previos y los impuestos.",
        },
    ),
    "own": scenario(
        "own.html",
        {"en": "/rent-or-sell-house-etf/", "it": "/it/affittare-o-vendere-casa-etf/", "es": "/es/alquilar-o-vender-casa-etf/"},
        {
            "en": "I own a house: rent it out or sell it and invest in ETFs? | Your ETF Plan",
            "it": "Ho una casa: la affitto o la vendo e investo in ETF? | Your ETF Plan",
            "es": "Tengo una casa: ¿la alquilo o la vendo e invierto en ETF? | Your ETF Plan",
        },
        {
            "en": "Calculator: keep your house empty, rent it out, or sell it and invest in ETFs. Net rental yield, tax on the sale and monthly income, in today's money.",
            "it": "Calcolatore: tenere la casa vuota, affittarla o venderla e investire in ETF. Rendimento netto dell'affitto, tasse sulla vendita ed entrata mensile, in euro di oggi.",
            "es": "Calculadora: dejar la casa vacía, alquilarla o venderla e invertir en ETF. Rentabilidad neta del alquiler, impuestos de la venta e ingreso mensual, en euros de hoy.",
        },
    ),
    "let": scenario(
        "let.html",
        {"en": "/buy-to-let-vs-etf/", "it": "/it/comprare-casa-da-affittare-o-etf/", "es": "/es/comprar-para-alquilar-o-etf/"},
        {
            "en": "Buy a home to rent out, or invest in ETFs? Buy-to-let vs ETF calculator | Your ETF Plan",
            "it": "Comprare una casa da affittare o investire in ETF? Calcolatore | Your ETF Plan",
            "es": "¿Comprar una casa para alquilar o invertir en ETF? Calculadora | Your ETF Plan",
        },
        {
            "en": "Calculator: buy a flat with a mortgage and rent it out, or invest the same money in ETFs. Rental yield, monthly cash flow and who ends up with more, in today's money.",
            "it": "Calcolatore: comprare un appartamento con il mutuo e affittarlo, o investire gli stessi soldi in ETF. Rendimento, flusso mensile e chi si ritrova con di più, in euro di oggi.",
            "es": "Calculadora: comprar un piso con hipoteca y alquilarlo, o invertir el mismo dinero en ETF. Rentabilidad, flujo mensual y quién acaba con más, en euros de hoy.",
        },
    ),
    "first": scenario(
        "first.html",
        {"en": "/how-to-buy-etf/", "it": "/it/come-comprare-etf/", "es": "/es/como-comprar-etf/"},
        {
            "en": "How to buy your first ETF, step by step (beginner guide) | Your ETF Plan",
            "it": "Come comprare il tuo primo ETF, passo per passo (guida per principianti) | Your ETF Plan",
            "es": "Cómo comprar tu primer ETF, paso a paso (guía para principiantes) | Your ETF Plan",
        },
        {
            "en": "Beginner guide: choose a broker, open the account, find a world ETF by its ISIN and set up a monthly plan. With a simple checklist.",
            "it": "Guida per principianti: scegliere il broker, aprire il conto, trovare un ETF mondiale con l'ISIN e impostare il PAC. Con una checklist semplice.",
            "es": "Guía para principiantes: elegir bróker, abrir la cuenta, encontrar un ETF mundial por su ISIN y programar aportaciones mensuales. Con una checklist sencilla.",
        },
    ),
    "fund": scenario(
        "fund.html",
        {"en": "/etf-vs-bank-fund/", "it": "/it/etf-o-fondo-della-banca/", "es": "/es/etf-o-fondo-del-banco/"},
        {
            "en": "ETF or your bank's fund? What the yearly costs add up to | Your ETF Plan",
            "it": "ETF o fondo della banca? Quanto ti costano davvero i costi annui | Your ETF Plan",
            "es": "¿ETF o el fondo de tu banco? Cuánto suman de verdad los costes anuales | Your ETF Plan",
        },
        {
            "en": "Calculator: compare a bank fund at about 1.5% a year with an ETF at 0.2%, with your amounts. The 5 questions to ask your bank and how to read the KID.",
            "it": "Calcolatore: confronta un fondo della banca a circa l'1,5% l'anno con un ETF allo 0,2%, con le tue cifre. Le 5 domande da fare in banca e come leggere il KID.",
            "es": "Calculadora: compara un fondo del banco a cerca del 1,5% anual con un ETF al 0,2%, con tus cantidades. Las 5 preguntas para tu banco y cómo leer el KID.",
        },
    ),
    "crash": scenario(
        "crash.html",
        {"en": "/when-markets-fall-etf/", "it": "/it/borsa-crolla-etf/", "es": "/es/bolsa-cae-etf/"},
        {
            "en": "Markets fall: what happens to your ETFs? 2008, 2020 and 2022 in euros | Your ETF Plan",
            "it": "Se la borsa crolla, cosa succede ai tuoi ETF? 2008, 2020 e 2022 in euro | Your ETF Plan",
            "es": "Si la bolsa cae, ¿qué pasa con tus ETF? 2008, 2020 y 2022 en euros | Your ETF Plan",
        },
        {
            "en": "Three real market falls in euros, on your amount: what you'd see on your screen at the worst, and what you had if you did nothing. What to do when markets fall.",
            "it": "Tre crolli veri in euro, sulla tua cifra: quanto vedresti sul conto nel momento peggiore, e quanto avevi senza far niente. Cosa fare quando la borsa scende e i tuoi ETF vanno in rosso.",
            "es": "Tres caídas reales en euros, con tu cantidad: cuánto verías en la cuenta en el peor momento, y cuánto tenías sin hacer nada. Qué hacer cuando la bolsa cae y tus ETF están en rojo.",
        },
    ),
    "monthly": scenario(
        "monthly.html",
        {"en": "/how-much-to-invest-in-etfs-monthly/", "it": "/it/pac-etf-quanto-investire-al-mese/", "es": "/es/cuanto-invertir-en-etf-al-mes/"},
        {
            "en": "How much to invest in ETFs every month? Calculator: €50, €100, €200 a month | Your ETF Plan",
            "it": "PAC in ETF: quanto investire ogni mese? Calcolatore 50, 100, 200 € al mese | Your ETF Plan",
            "es": "¿Cuánto invertir en ETF cada mes? Calculadora: 50, 100, 200 € al mes | Your ETF Plan",
        },
        {
            "en": "Calculator: what €50, €100, €200 or your own amount a month in ETFs can become in 10, 20 or 30 years, in euros. How much to keep in the bank first, what waiting costs, taxes.",
            "it": "Calcolatore PAC: cosa possono diventare 50, 100, 200 € al mese, o la tua cifra, investendo in ETF per 10, 20 o 30 anni, in euro. Quanto tenere prima in banca, quanto costa aspettare, tasse.",
            "es": "Calculadora: en qué se pueden convertir 50, 100, 200 € al mes, o tu cantidad, invirtiendo en ETF durante 10, 20 o 30 años, en euros. Cuánto dejar antes en el banco, lo que cuesta esperar, impuestos.",
        },
    ),
    "tax": scenario(
        "tax.html",
        {"en": "/etf-taxes-when-you-sell/", "it": "/it/tasse-etf-quando-vendi/", "es": "/es/impuestos-etf-al-vender/"},
        {
            "en": "ETF taxes: what you pay when you sell (calculator, Italy and Spain) | Your ETF Plan",
            "it": "Tasse sugli ETF: quanto paghi quando vendi (calcolatore 26% e bollo) | Your ETF Plan",
            "es": "Impuestos de los ETF: cuánto pagas al vender (calculadora por tramos) | Your ETF Plan",
        },
        {
            "en": "Calculator: what you paid, what it's worth today, the tax when you sell and what you take home, in euros. ETF tax rules in Italy and Spain in plain words.",
            "it": "Calcolatore: quanto hai versato, quanto vale oggi, le tasse quando vendi l'ETF e quanto ti resta, in euro. 26%, titoli di Stato al 12,5%, bollo, minusvalenze: le regole dette semplici.",
            "es": "Calculadora: lo que metiste, lo que vale hoy, el impuesto al vender el ETF y lo que te queda, en euros. Tramos del ahorro, traspasos, pérdidas y Modelo 720, explicado fácil.",
        },
    ),
    "bonds": scenario(
        "bonds.html",
        {"en": "/government-bonds-or-etf/", "it": "/it/btp-o-etf/", "es": "/es/letras-del-tesoro-o-etf/"},
        {
            "en": "Government bonds or ETFs? Calculator: what each leaves you | Your ETF Plan",
            "it": "BTP o ETF? Calcolatore: cosa ti resta dopo le tasse (12,5% e 26%) | Your ETF Plan",
            "es": "¿Letras del Tesoro o ETF? Calculadora: lo que te queda tras impuestos | Your ETF Plan",
        },
        {
            "en": "Calculator: your money in government bonds or in a world ETF, for the years you pick, in euros and in today's money. When each one makes sense, and the bond risk few people mention.",
            "it": "Calcolatore: i tuoi soldi in BTP o in un ETF mondiale, per gli anni che scegli, in euro e dopo le tasse (12,5% e 26%, bollo). Quando conviene l'uno o l'altro, il rischio dei BTP lunghi, ISEE ed eredità.",
            "es": "Calculadora: tu dinero en Letras del Tesoro y bonos o en un ETF mundial, para los años que elijas, en euros y después de impuestos. Cuándo conviene cada uno, cómo comprar Letras y cómo tributan.",
        },
    ),
    "learn": scenario(
        "learn.html",
        {"en": "/what-is-an-etf/", "it": "/it/cosa-sono-gli-etf/", "es": "/es/que-es-un-etf/"},
        {
            "en": "What is an ETF? Explained simply, in 5 minutes | Your ETF Plan",
            "it": "Cosa sono gli ETF? Spiegati semplice, in 5 minuti | Your ETF Plan",
            "es": "¿Qué es un ETF? Explicado fácil, en 5 minutos | Your ETF Plan",
        },
        {
            "en": "ETFs for beginners in 7 short lessons: what an ETF and an index are, stocks and bonds, accumulating or distributing, risk, costs and safety. With a 4-question quiz.",
            "it": "Gli ETF per principianti in 7 lezioni brevi: cos'è un ETF, cos'è un indice, azioni e obbligazioni, accumulazione o distribuzione, rischio, costi e sicurezza. Con un quiz.",
            "es": "Los ETF para principiantes en 7 lecciones cortas: qué es un ETF y un índice, acciones y bonos, acumulación o distribución, riesgo, costes y seguridad. Con un test.",
        },
    ),
    "retire": scenario(
        "retire.html",
        {"en": "/retired-rental-or-etf/", "it": "/it/pensione-affitto-o-etf/", "es": "/es/jubilado-alquiler-o-etf/"},
        {
            "en": "Retired with a rental flat: keep renting or sell and invest in ETFs? | Your ETF Plan",
            "it": "In pensione con una casa in affitto: tenerla o venderla e investire in ETF? | Your ETF Plan",
            "es": "Jubilado con un piso alquilado: ¿seguir alquilando o vender e invertir en ETF? | Your ETF Plan",
        },
        {
            "en": "Retired with a flat to rent? Compare the net rent with a steady monthly income from a calm mix of ETFs (shares and bonds), money available any day, and how long it lasts.",
            "it": "In pensione con una casa in affitto? Confronta l'affitto netto con un'entrata mensile da un mix tranquillo di ETF (azioni e obbligazioni), soldi disponibili quando vuoi e quanto durano.",
            "es": "¿Jubilado con un piso alquilado? Compara el alquiler neto con un ingreso mensual de una mezcla tranquila de ETF (acciones y bonos), dinero disponible cuando quieras y cuánto dura.",
        },
    ),
}
PAGES = MAIN  # kept for older references


def langs(group: dict) -> list:
    return [k for k in group if not k.startswith("_")]


def head_for(group: dict, lang: str) -> str:
    p = group[lang]
    url = SITE + p["path"]
    e = html.escape
    alt = "".join(
        f'<link rel="alternate" hreflang="{l}" href="{SITE}{group[l]["path"]}">\n'
        for l in langs(group)
    )
    alt += f'<link rel="alternate" hreflang="x-default" href="{SITE}{group["en"]["path"]}">\n'
    return f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="page-lang" content="{lang}">
<title>{e(p['title'])}</title>
<meta name="description" content="{e(p['description'])}">
<link rel="canonical" href="{url}">
{alt}<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/logo.png">
<meta name="theme-color" content="#1f6b52">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Your ETF Plan">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{e(p['title'])}">
<meta property="og:description" content="{e(p['description'])}">
<meta property="og:image" content="{SITE}{p['og_image']}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="{p['og_locale']}">
<meta name="twitter:card" content="summary_large_image">
<style>body{{margin:0}}img{{max-width:100%}}[hidden]{{display:none!important}}</style>
"""


def json_ld(group: dict, lang: str, faqs: list) -> str:
    p = group[lang]
    data = [
        {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": p["title"].split(" | ")[0] if group is not GROUPS["main"] else "Your ETF Plan",
            "url": SITE + p["path"],
            "description": p["description"],
            "applicationCategory": "FinanceApplication",
            "operatingSystem": "Any",
            "inLanguage": lang,
            "isAccessibleForFree": True,
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
            "author": {"@type": "Person", "name": "Marco"},
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "inLanguage": lang,
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q,
                    "acceptedAnswer": {"@type": "Answer", "text": a},
                }
                for q, a in faqs
            ],
        },
    ]
    body = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{body}\n</script>\n'


def wrap(group: dict, lang: str, fragment: str) -> str:
    # Drop the fragment's own <title>; the per-language head carries the SEO title.
    fragment = re.sub(r"<title>.*?</title>\s*", "", fragment, count=1, flags=re.S)
    style_end = fragment.index("</style>") + len("</style>")
    head_part, body_part = fragment[:style_end], fragment[style_end:]
    return (
        f'<!doctype html>\n<html lang="{lang}">\n<head>\n{head_for(group, lang)}{head_part}\n'
        f"</head>\n<body>{body_part}\n</body>\n</html>\n"
    )


FOOTER = '<p class="foot" style="text-align:center">© 2026 youretfplan.com</p>'
FOOTER_SITE = (
    '<p class="foot" style="text-align:center">© 2026 youretfplan.com · '
    '<a href="/" hreflang="en" lang="en">English</a> · '
    '<a href="/it/" hreflang="it" lang="it">Italiano</a> · '
    '<a href="/es/" hreflang="es" lang="es">Español</a></p>'
)


# "Other situations and guides" block, added to every scenario and guide page by the
# build (before the disclaimer), so each page links to all the others in its language:
# readers get a next step and search engines can reach every page from every page.
DISC = '<p class="disclaimer" data-t="disc"></p>'
SITUATIONS = ["bank", "buy", "inherit", "own", "let", "retire"]
GUIDE_PAGES = ["learn", "first", "fund", "crash", "monthly", "tax", "bonds"]
LINK_LABELS = {
    "bank": {"en": "Money in the bank or in ETFs?", "it": "Soldi in banca o in ETF?", "es": "¿Dinero en el banco o en ETF?"},
    "buy": {"en": "Buy your home, or rent and invest in ETFs?", "it": "Comprare casa, o stare in affitto e investire in ETF?", "es": "¿Comprar casa, o alquilar e invertir en ETF?"},
    "inherit": {"en": "You inherited money or a house", "it": "Hai ereditato soldi o una casa", "es": "Has heredado dinero o una casa"},
    "own": {"en": "You own a house: rent it out or sell it?", "it": "Hai una casa: affittarla o venderla?", "es": "Tienes una casa: ¿alquilarla o venderla?"},
    "let": {"en": "Buy a flat to rent out, or ETFs?", "it": "Comprare casa da affittare, o ETF?", "es": "¿Comprar un piso para alquilar, o ETF?"},
    "retire": {"en": "Retired with a rented-out flat", "it": "In pensione con una casa in affitto", "es": "Jubilado con un piso alquilado"},
    "learn": {"en": "What is an ETF?", "it": "Cosa sono gli ETF?", "es": "¿Qué es un ETF?"},
    "first": {"en": "How to buy your first ETF", "it": "Come comprare il primo ETF", "es": "Cómo comprar tu primer ETF"},
    "fund": {"en": "ETF or the bank's fund?", "it": "ETF o il fondo della banca?", "es": "¿ETF o el fondo del banco?"},
    "crash": {"en": "When markets fall", "it": "Quando la borsa crolla", "es": "Cuando la bolsa cae"},
    "monthly": {"en": "How much to invest in ETFs each month", "it": "Quanto investire in ETF ogni mese", "es": "Cuánto invertir en ETF cada mes"},
    "bonds": {"en": "Government bonds or ETFs?", "it": "BTP o ETF?", "es": "¿Letras del Tesoro o ETF?"},
    "tax": {"en": "ETF taxes: what you pay when you sell", "it": "Tasse sugli ETF: quanto paghi quando vendi", "es": "Impuestos de los ETF: lo que pagas al vender"},
}
LINK_HEADS = {
    "situations": {"en": "Other situations", "it": "Altre situazioni", "es": "Otras situaciones"},
    "guides": {"en": "Understand ETFs", "it": "Capire gli ETF", "es": "Entender los ETF"},
    "aria": {"en": "Other situations and guides", "it": "Altre situazioni e guide", "es": "Otras situaciones y guías"},
}
MORE_CSS = (
    "<style>.more-guides{margin:28px 0 8px;padding:18px 20px;border:2px solid var(--line);border-radius:16px;background:var(--surface)}"
    ".more-guides h2{font-size:1rem;margin:0 0 8px}.more-guides h2+ul{margin-bottom:14px}"
    ".more-guides ul{list-style:none;margin:0;padding:0;display:grid;gap:6px}"
    ".more-guides a{color:var(--ink);font-weight:600;text-decoration:underline;text-underline-offset:3px;display:inline-block;padding:3px 0}"
    "@media(min-width:640px){.more-guides ul{grid-template-columns:1fr 1fr;column-gap:20px}}</style>"
)


def more_guides(gname: str, lang: str) -> str:
    def items(names):
        return "".join(
            f'<li><a href="{GROUPS[n][lang]["path"]}">{LINK_LABELS[n][lang]}</a></li>'
            for n in names if n != gname and n in GROUPS
        )
    return (
        f'{MORE_CSS}<nav class="more-guides" aria-label="{LINK_HEADS["aria"][lang]}">'
        f'<h2>{LINK_HEADS["situations"][lang]}</h2><ul>{items(SITUATIONS)}</ul>'
        f'<h2>{LINK_HEADS["guides"][lang]}</h2><ul>{items(GUIDE_PAGES)}</ul></nav>\n  '
    )


async def main() -> None:
    tmp = ROOT / ".build"
    tmp.mkdir(exist_ok=True)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        for gname, group in GROUPS.items():
            fragment = group["_src"].read_text(encoding="utf-8")
            if gname == "main":
                assert FOOTER in fragment, "footer line not found in src/page.html"
                fragment = fragment.replace(FOOTER, FOOTER_SITE)
            for lang in langs(group):
                p = group[lang]
                raw = tmp / f"{gname}-{lang}.html"
                frag = fragment
                if gname != "main":
                    assert DISC in frag, f"disclaimer not found in {group['_src'].name}"
                    frag = frag.replace(DISC, more_guides(gname, lang) + DISC, 1)
                raw.write_text(wrap(group, lang, frag), encoding="utf-8")
                ctx = await browser.new_context(
                    viewport={"width": 820, "height": 1000},
                    timezone_id=p["timezone"],
                    locale=p["locale"],
                )
                page = await ctx.new_page()
                errors = []
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                await page.goto(raw.as_uri())
                await page.wait_for_timeout(300)
                if errors:
                    raise SystemExit(f"[{gname} {lang}] script error: {errors}")
                faqs = await page.eval_on_selector_all(
                    "details:not(#glossary):not(.assume)",
                    "els => els.map(d => [d.querySelector('summary').innerText.trim(), d.querySelector('div').innerText.trim()])",
                )
                out = "<!doctype html>\n" + await page.evaluate("document.documentElement.outerHTML")
                out = out.replace("</head>", json_ld(group, lang, faqs) + "</head>", 1)
                p["file"].parent.mkdir(parents=True, exist_ok=True)
                p["file"].write_text(out + "\n", encoding="utf-8")
                await ctx.close()
                print(f"built {p['file'].relative_to(ROOT)} ({len(out)//1024} KB, {len(faqs)} FAQs)")
        await browser.close()

    urls = []
    for group in GROUPS.values():
        for lang in langs(group):
            p = group[lang]
            alts = "".join(
                f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{SITE}{group[l]["path"]}"/>'
                for l in langs(group)
            )
            alts += f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{group["en"]["path"]}"/>'
            urls.append(
                f"  <url>\n    <loc>{SITE}{p['path']}</loc>\n    <lastmod>{LASTMOD}</lastmod>{alts}\n  </url>"
            )
    (PUBLIC / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(urls) + "\n</urlset>\n",
        encoding="utf-8",
    )
    (PUBLIC / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nDisallow: /v2/\nDisallow: /v3/\nDisallow: /api/\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8"
    )
    print("built public/sitemap.xml, public/robots.txt")

    # Previews of redesigns at /v2/ (hook first) and /v3/ (guided plan with illustrations):
    # not indexed, no tracking, language switches in place. Not in the sitemap.
    for name in ("v2", "v3"):
        src = (ROOT / "src" / f"{name}.html").read_text(encoding="utf-8")
        src = re.sub(r"<title>.*?</title>\s*", "", src, count=1, flags=re.S)
        head = (
            '<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            '<meta name="robots" content="noindex">\n'
            "<title>Your ETF Plan (preview)</title>\n"
            '<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
            "<style>body{margin:0}</style>\n"
        )
        end = src.index("</style>") + len("</style>")
        out = f'<!doctype html>\n<html lang="en">\n<head>\n{head}{src[:end]}\n</head>\n<body>{src[end:]}\n</body>\n</html>\n'
        (PUBLIC / name).mkdir(exist_ok=True)
        (PUBLIC / name / "index.html").write_text(out, encoding="utf-8")
        print(f"built public/{name}/index.html (preview, noindex)")

if __name__ == "__main__":
    asyncio.run(main())
