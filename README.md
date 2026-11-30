# tecnoagro-web

Public website of Tecno Agro S.R.L. — https://www.tecnoagro.com.py

Plain static site: HTML and CSS, no framework, no build step.

## Folders

- `site/` — everything that is published. This is the only folder GitHub Pages serves.
- `docs/` — private project notes, kept on the developer's PC only (ignored by git).
- `.github/workflows/publicar-sitio.yml` — publishes `site/` to GitHub Pages on every push to `main`.

## Working on it

Open the folder in VS Code, right-click `site/index.html` → **Show Preview** (Live Preview extension).

## Changing the styles

Every page links the stylesheet as `css/site.css?v=<date>`. GitHub Pages lets browsers keep a file for 10 minutes, so after a push a recent visitor could get the new HTML with the old CSS. When `site/css/site.css` changes, change the `?v=` date in all six pages (find and replace across `site/`) in the same commit, so browsers fetch the new file at once.

## Hosting

GitHub Pages, published by the workflow in `.github/workflows/publicar-sitio.yml` (Settings > Pages > Source: GitHub Actions).
Every push to `main` publishes the site. The old Wix addresses (`/soja`, `/copia-de-fertilizantes-foliares`, `/copia-de-inoculantes`) are small pages in `site/` that forward to the new ones.
