# tecnoagro-web

Public website of Tecno Agro S.R.L. — https://www.tecnoagro.com.py

Static site: HTML and CSS, no framework. One small build script (Python, standard library only) writes the
published site in five languages: Spanish, English, Portuguese (Brazil), Chinese simplified and Chinese traditional.

## Folders

- `fuente/` — the site as you edit it, in Spanish. The only pages anyone edits.
  - `fuente/_partes/` — blocks shared by every page, written once: icon set (`iconos`), top bar with the language
    menu (`aviso`), header (`cabecera`), footer (`pie`). A page includes one with `<!-- incluir: cabecera -->`.
  - `fuente/_idiomas/` — the translations: `en.json`, `pt.json`, `zh-hans.json`, `zh-hant.json` (Spanish text →
    translated text), and `iguales.txt` (product and brand names written the same in every language).
- `tools/construir.py` — builds `publicar/` from `fuente/`.
- `publicar/` — the built site. Not kept in git; GitHub builds its own copy when it publishes.
- `docs/` — private project notes, kept on the developer's PC only (ignored by git).
- `.github/workflows/publicar-sitio.yml` — builds and publishes the site on every push to `main`.

## Working on it

1. Edit the Spanish pages in `fuente/` (and the shared blocks in `fuente/_partes/`).
2. Build: in the VS Code terminal, from the repository folder, run `python tools/construir.py`
   (needs Python 3.10 or newer on the PC).
3. Preview: right-click `publicar/index.html` → **Show Preview** (Live Preview extension). The other languages are in
   `publicar/en/`, `publicar/pt/`, `publicar/zh-hans/`, `publicar/zh-hant/`.

If you change or add a Spanish text on a translated page, the build stops and lists the texts that have no translation
yet. Add each one, with its translation, to the four files in `fuente/_idiomas/`. A translation must keep the numbers
of its Spanish text, or the build stops too: guarantees, doses and years cannot change between languages.

The jobs page (`trabaja-con-nosotros.html`) is Spanish only; the forwarding pages for old Wix addresses are copied as
they are.

## Languages

- Every page has a language menu in the top bar, and tells search engines where its other languages are.
- On a first visit to the Spanish home page, `fuente/js/idioma.js` opens the home page in the visitor's browser
  language: Portuguese, Chinese (traditional for Taiwan, Hong Kong, Macao; simplified otherwise) or English; Spanish
  and Guaraní stay in Spanish; any other language gets English. A language picked in the menu is remembered.
- The Chinese translations need a review by a native reader before they are relied on.

## Link previews

When a page is shared on WhatsApp, Facebook, LinkedIn or X, the app shows a card with a picture and the page's own
title and description, in the page's language. The build writes the tags for it. The pictures are
`fuente/img/compartir-<language>.jpg`, 1200 x 630 and under 300 KB. WhatsApp keeps an old preview for a while, so
a change can take days to show on a link already shared; Facebook's Sharing Debugger refreshes it at once.

## Changing the styles

Every page links the stylesheet as `css/site.css?v=<date>`. GitHub Pages lets browsers keep a file for 10 minutes, so
after a push a recent visitor could get the new HTML with the old CSS. When `fuente/css/site.css` changes, change the
`?v=` date in the six pages in `fuente/` (find and replace) in the same commit, so browsers fetch the new file at once.

## Every July

The company was founded in July 1989. Each July, raise the age by one in `fuente/index.html` (the seal's number and its
`aria-label`, and the last step of "Nuestra trayectoria", whose year also changes), and update those texts in the four
translation files.

## Hosting

GitHub Pages, published by the workflow in `.github/workflows/publicar-sitio.yml` (Settings > Pages > Source: GitHub
Actions). Every push to `main` builds and publishes the site. The old Wix addresses (`/soja`,
`/copia-de-fertilizantes-foliares`, `/copia-de-inoculantes`) are small pages that forward to the new ones.
