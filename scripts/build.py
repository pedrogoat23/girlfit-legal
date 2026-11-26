"""Gera as páginas do site a partir dos textos em fonte/ (português), fonte/en/, fonte/es/ e
fonte/<lingua>/ (as outras línguas: terms.md e privacy.md, traduzidos do inglês).

Uso (na pasta girlfit-legal):  python3 -I scripts/build.py [--out PASTA]
  --out PASTA  gera numa outra pasta (pra conferir sem mexer no site); padrão: a própria pasta.

Só usa a biblioteca padrão do Python. Entende o markdown que os textos usam: títulos,
parágrafos, listas (com um nível dentro), tabelas, negrito, links e linhas (---).

Endereços (estáveis; os de português são os do App Store Connect, não mudar):
  pt  /termos/       /privacidade/
  en  /en/terms/     /en/privacy/
  es  /es/terminos/  /es/privacidad/
  outras  /<lingua>/terms/  /<lingua>/privacy/   (de, fr, zh-Hans, pt-PT…)

As outras línguas entram sozinhas quando fonte/<lingua>/ tem terms.md e privacy.md. Os textos
fixos da página (menu, "Sumário", país…) de cada uma ficam em scripts/linguas.json. Elas não
têm página inicial própria: o seletor e a marca levam aos Termos daquela língua. Árabe, hebraico
e urdu saem da direita pra esquerda (dir="rtl").
"""

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://pedrogoat23.github.io/girlfit-legal"
EMAIL = "girlfitapp@gmail.com"
OUT = ROOT

# Cada língua: pasta no site, pasta dos textos e os textos fixos da página.
# "terms" e "privacy" são as mesmas páginas nas três línguas (o seletor de língua liga uma à outra).
LANGS = {
    "pt": {
        "html_lang": "pt-BR",
        "name": "Português",
        "dir": "",
        "source": "fonte",
        "pages": {
            "terms": ("termos", "Termos de Uso", "Regras de uso e assinatura do app GirlFit."),
            "privacy": ("privacidade", "Política de Privacidade", "Como o app GirlFit cuida dos seus dados."),
        },
        "nav": {"terms": "Termos", "privacy": "Privacidade"},
        "nav_label": "Páginas",
        "langs_label": "Idioma",
        "updated": "Última atualização",
        "toc": "Sumário",
        "country": "Brasil",
        "contact": "Contato e privacidade",
        "index_title": "GirlFit · Termos e Privacidade",
        "index_description": "Termos de Uso e Política de Privacidade do app GirlFit.",
        "index_icon_alt": "Ícone do app GirlFit",
        "index_lead": "Treino feminino, dieta flexível e a Britney, sua assistente. Aqui estão as regras do app e como cuidamos dos seus dados.",
        "index_terms": "Assinatura, renovação, cancelamento, avisos de saúde e regras de uso.",
        "index_privacy": "Quais dados usamos, com quem compartilhamos e como excluir a sua conta.",
        "index_help": "Dúvidas, pedidos sobre seus dados ou suporte:",
    },
    "en": {
        "html_lang": "en",
        "name": "English",
        "dir": "en/",
        "source": "fonte/en",
        "pages": {
            "terms": ("terms", "Terms of Use", "Rules for using and subscribing to the GirlFit app."),
            "privacy": ("privacy", "Privacy Policy", "How the GirlFit app takes care of your data."),
        },
        "nav": {"terms": "Terms", "privacy": "Privacy"},
        "nav_label": "Pages",
        "langs_label": "Language",
        "updated": "Last updated",
        "toc": "Contents",
        "country": "Brazil",
        "contact": "Contact and privacy",
        "index_title": "GirlFit · Terms and Privacy",
        "index_description": "Terms of Use and Privacy Policy of the GirlFit app.",
        "index_icon_alt": "GirlFit app icon",
        "index_lead": "Women's workouts, a flexible diet and Britney, your assistant. Here are the app's rules and how we take care of your data.",
        "index_terms": "Subscription, renewal, cancellation, health notices and rules of use.",
        "index_privacy": "What data we use, who we share it with and how to delete your account.",
        "index_help": "Questions, data requests or support:",
    },
    "es": {
        "html_lang": "es",
        "name": "Español",
        "dir": "es/",
        "source": "fonte/es",
        "pages": {
            "terms": ("terminos", "Términos de Uso", "Reglas de uso y suscripción de la app GirlFit."),
            "privacy": ("privacidad", "Política de Privacidad", "Cómo la app GirlFit cuida tus datos."),
        },
        "nav": {"terms": "Términos", "privacy": "Privacidad"},
        "nav_label": "Páginas",
        "langs_label": "Idioma",
        "updated": "Última actualización",
        "toc": "Índice",
        "country": "Brasil",
        "contact": "Contacto y privacidad",
        "index_title": "GirlFit · Términos y Privacidad",
        "index_description": "Términos de Uso y Política de Privacidad de la app GirlFit.",
        "index_icon_alt": "Ícono de la app GirlFit",
        "index_lead": "Entrenamiento para mujeres, dieta flexible y Britney, tu asistente. Aquí están las reglas de la app y cómo cuidamos tus datos.",
        "index_terms": "Suscripción, renovación, cancelación, avisos de salud y reglas de uso.",
        "index_privacy": "Qué datos usamos, con quién los compartimos y cómo eliminar tu cuenta.",
        "index_help": "Dudas, solicitudes sobre tus datos o soporte:",
    },
}

UPDATED_LINE = re.compile(r"^\*\*(?:Última atualização|Last updated|Última actualización):\*\*")
# Nas outras línguas, a data é a primeira linha "**<rótulo>:** <data>" antes da primeira seção.
UPDATED_ANY = re.compile(r"^\*\*([^*]+?)[:：]\*\*\s*(\S.*)$")


def add_languages() -> None:
    """Junta ao LANGS cada fonte/<lingua>/ com terms.md e privacy.md (fora en e es)."""
    chrome = json.loads((ROOT / "scripts" / "linguas.json").read_text(encoding="utf-8"))
    for folder in sorted((ROOT / "fonte").iterdir()):
        code = folder.name
        if not folder.is_dir() or code in LANGS or code in ("en", "es"):
            continue
        if not all((folder / f"{name}.md").exists() for name in ("terms", "privacy")):
            print(f"Pulada: fonte/{code}/ ainda não tem terms.md e privacy.md.")
            continue
        conf = chrome.get(code)
        if conf is None:
            sys.exit(f"fonte/{code}/: falta a língua em scripts/linguas.json.")
        LANGS[code] = {
            **conf,
            "html_lang": code,
            "text_dir": conf["dir"],
            "dir": f"{code}/",
            "source": f"fonte/{code}",
            # Nome e descrição vêm do título (# ...) de cada texto.
            "pages": {"terms": ("terms", None, None), "privacy": ("privacy", None, None)},
            "updated": None,
            "has_index": False,
        }


def slug(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text).lower()
    table = str.maketrans("áàâãéêíóôõúüçñ", "aaaaeeiooouucn")
    plain = re.sub(r"[^a-z0-9]+", "-", text.translate(table)).strip("-")
    # Escrita sem letras latinas (árabe, chinês, hindi…): o número da seção ("3.8" → s3-8).
    if not plain or not re.search(r"[a-z]", plain):
        number = re.match(r"\s*(\d+(?:\.\d+)*)", text)
        plain = "s" + number.group(1).replace(".", "-") if number else re.sub(r"\W+", "-", text).strip("-")
    return plain


def inline(text: str) -> str:
    out = html.escape(text, quote=False)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(
        r"\[([^\]]+)\]\(([^)\s]+)\)",
        lambda m: f'<a href="{html.escape(m.group(2))}">{m.group(1)}</a>',
        out,
    )
    out = re.sub(
        r"(?<![\w@./\"])([\w.+-]+@[\w-]+\.[\w.]+\w)",
        r'<a href="mailto:\1">\1</a>',
        out,
    )
    return out


def cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def render_table(lines: list[str]) -> str:
    head = cells(lines[0])
    rows = [cells(line) for line in lines[2:]]
    th = "".join(f"<th>{inline(h)}</th>" for h in head)
    body = []
    for row in rows:
        tds = "".join(
            f'<td data-label="{html.escape(re.sub(r"[*]", "", head[i]))}">{inline(c)}</td>'
            for i, c in enumerate(row)
        )
        body.append(f"<tr>{tds}</tr>")
    return f"<table><thead><tr>{th}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def render_list(lines: list[str]) -> str:
    out = ["<ul>"]
    nested = False
    for line in lines:
        is_child = line.startswith("  - ")
        text = inline(line.strip()[2:])
        if is_child and not nested:
            out[-1] = out[-1].removesuffix("</li>")
            out.append("<ul>")
            nested = True
        elif not is_child and nested:
            out.append("</ul></li>")
            nested = False
        out.append(f"<li>{text}</li>")
    if nested:
        out.append("</ul></li>")
    out.append("</ul>")
    return "".join(out)


def render(md: str, generic: bool = False) -> tuple[str, str, list[tuple[str, str]], str, str]:
    """generic: língua nova (o rótulo da data vem do próprio texto)."""
    lines = md.splitlines()
    title = ""
    updated = ""
    label = ""
    used: set[str] = set()
    toc: list[tuple[str, str]] = []
    blocks: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("# "):
            title = line[2:].strip()
            i += 1
            continue
        if not generic and UPDATED_LINE.match(line):
            updated = UPDATED_LINE.sub("", line).strip()
            i += 1
            continue
        if generic and not updated and not toc and UPDATED_ANY.match(line):
            label, updated = UPDATED_ANY.match(line).groups()
            i += 1
            continue
        if line.startswith("## ") or line.startswith("### "):
            level = 2 if line.startswith("## ") else 3
            text = line[level + 1 :].strip()
            anchor = slug(text)
            while generic and anchor in used:
                anchor += "-"
            used.add(anchor)
            if level == 2:
                toc.append((anchor, text))
            blocks.append(f'<h{level} id="{anchor}">{inline(text)}</h{level}>')
            i += 1
            continue
        if line.strip() == "---":
            blocks.append("<hr>")
            i += 1
            continue
        if line.startswith("|"):
            group = []
            while i < len(lines) and lines[i].startswith("|"):
                group.append(lines[i])
                i += 1
            blocks.append(render_table(group))
            continue
        if line.startswith("- "):
            group = []
            while i < len(lines) and (lines[i].startswith("- ") or lines[i].startswith("  - ")):
                group.append(lines[i])
                i += 1
            blocks.append(render_list(group))
            continue
        group = []
        while i < len(lines) and lines[i].strip() and not re.match(r"(#|\||- |---)", lines[i]):
            group.append(inline(lines[i].strip()))
            i += 1
        blocks.append(f"<p>{'<br>'.join(group)}</p>")
    return title, updated, toc, "\n".join(blocks), label


def page_path(lang: str, page: str) -> str:
    """Caminho da página no site, sem a barra do começo ("" = início da língua). Língua sem
    página inicial: o início dela são os Termos."""
    conf = LANGS[lang]
    if not page and not conf.get("has_index", True):
        page = "terms"
    return conf["dir"] + (f"{conf['pages'][page][0]}/" if page else "")


def lang_switcher(lang: str, page: str, up: str) -> str:
    conf = LANGS[lang]
    current_attr = ' aria-current="page"'
    links = "".join(
        f'<a href="{up}{page_path(code, page) or "./"}" hreflang="{other["html_lang"]}" lang="{other["html_lang"]}"'
        f'{current_attr if code == lang else ""}>{other["name"]}</a>'
        for code, other in LANGS.items()
    )
    nav = f'<nav class="langs" aria-label="{conf["langs_label"]}">{links}</nav>'
    if len(LANGS) <= 3:
        return nav
    # Muitas línguas: um menu que abre (sem JavaScript), com a língua atual à mostra.
    return (
        f'<details class="langs"><summary>{conf["langs_label"]}: {conf["name"]}</summary>'
        f"{nav}</details>"
    )


def shell(*, lang: str, page: str, title: str, description: str, body: str) -> str:
    conf = LANGS[lang]
    path = page_path(lang, page)
    up = "../" * path.count("/")
    current_attr = ' aria-current="page"'
    nav = "".join(
        f'<a href="{up}{page_path(lang, key)}"{current_attr if key == page else ""}>{label}</a>'
        for key, label in conf["nav"].items()
    )
    alternates = "\n".join(
        f'<link rel="alternate" hreflang="{other["html_lang"]}" href="{BASE_URL}/{page_path(code, page)}">'
        for code, other in LANGS.items()
        if page or other.get("has_index", True)
    )
    home = up + page_path(lang, "")
    rtl = ' dir="rtl"' if conf.get("text_dir") == "rtl" else ""
    return f"""<!DOCTYPE html>
<html lang="{conf["html_lang"]}"{rtl}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<meta name="theme-color" content="#fff6f8" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#140f13" media="(prefers-color-scheme: dark)">
<link rel="canonical" href="{BASE_URL}/{path}">
{alternates}
<link rel="alternate" hreflang="x-default" href="{BASE_URL}/{page_path("pt", page)}">
<link rel="icon" type="image/png" href="{up}assets/favicon.png">
<link rel="apple-touch-icon" href="{up}assets/icon.png">
<link rel="stylesheet" href="{up}assets/style.css">
</head>
<body>
<header class="top"><div class="top-inner">
<a class="brand" href="{home or './'}"><img src="{up}assets/icon.png" alt="" width="34" height="34"><span>GirlFit</span></a>
<nav aria-label="{conf["nav_label"]}">{nav}</nav>
</div></header>
<main>
{lang_switcher(lang, page, up)}
{body}
</main>
<footer>
<p>GirlFit · Pedro Antônio Marcos de Souza · {conf["country"]}<br>
{conf["contact"]}: <a href="mailto:{EMAIL}">{EMAIL}</a></p>
</footer>
</body>
</html>
"""


def build_page(lang: str, page: str) -> str:
    conf = LANGS[lang]
    folder, name, description = conf["pages"][page]
    source = ROOT / conf["source"] / f"{folder}.md"
    md = source.read_text(encoding="utf-8")
    if "A CONFIRMAR" in md or "TO CONFIRM" in md or "POR CONFIRMAR" in md or "[CONFIRMAR" in md:
        sys.exit(f"{source.relative_to(ROOT)} ainda tem um trecho a confirmar. Resolva antes de publicar.")
    generic = conf["updated"] is None
    title, updated, toc, content, label = render(md, generic)
    if not title or not updated:
        sys.exit(f"{source.relative_to(ROOT)}: falta o título (# ...) ou a linha da data.")
    if generic:
        name, description = title, title
    items = "".join(f'<li><a href="#{a}">{inline(t)}</a></li>' for a, t in toc)
    body = (
        f"<h1>{inline(title)}</h1>\n"
        f'<p class="updated">{html.escape(label) if generic else conf["updated"]}: {html.escape(updated)}</p>\n'
        f'<details class="toc"><summary>{conf["toc"]}</summary><ol>{items}</ol></details>\n'
        f"{content}"
    )
    path = page_path(lang, page)
    out = OUT / path / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    page_title = name if generic and "GirlFit" in name else f"{name} · GirlFit"
    out.write_text(
        shell(lang=lang, page=page, title=page_title, description=description, body=body),
        encoding="utf-8",
    )
    return f"{path}index.html"


def build_index(lang: str) -> str:
    conf = LANGS[lang]
    terms_folder, terms_name, _ = conf["pages"]["terms"]
    privacy_folder, privacy_name, _ = conf["pages"]["privacy"]
    up = "../" if conf["dir"] else ""
    body = f"""<section class="hero">
<img src="{up}assets/icon.png" alt="{conf["index_icon_alt"]}" width="96" height="96">
<h1>GirlFit</h1>
<p>{conf["index_lead"]}</p>
</section>
<div class="cards">
<a class="card" href="{terms_folder}/"><strong>{terms_name}</strong><span>{conf["index_terms"]}</span></a>
<a class="card" href="{privacy_folder}/"><strong>{privacy_name}</strong><span>{conf["index_privacy"]}</span></a>
</div>
<p class="updated">{conf["index_help"]} <a href="mailto:{EMAIL}">{EMAIL}</a></p>"""
    out = OUT / conf["dir"] / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        shell(
            lang=lang,
            page="",
            title=conf["index_title"],
            description=conf["index_description"],
            body=body,
        ),
        encoding="utf-8",
    )
    return f"{conf['dir']}index.html"


if __name__ == "__main__":
    if "--out" in sys.argv:
        OUT = Path(sys.argv[sys.argv.index("--out") + 1]).resolve()
        if OUT != ROOT and (ROOT / "assets").exists():
            import shutil

            shutil.copytree(ROOT / "assets", OUT / "assets", dirs_exist_ok=True)
    add_languages()
    built = []
    for code, conf in LANGS.items():
        for key in conf["pages"]:
            built.append(build_page(code, key))
        if conf.get("has_index", True):
            built.append(build_index(code))
    print("Páginas geradas: " + ", ".join(built))
