# Выкладка лендинга

Статический сайт: `index.html` (CSS и JS встроены, внешних зависимостей нет). Цель — https://landing.stream-cad.ru/.

## Копировать (только это)

| Путь | Состав |
| --- | --- |
| `index.html` | ~218 КБ (223 159 байт в коммите `main` на 02.01.2027), вся страница |
| `robots.txt`, `sitemap.xml`, `site.webmanifest` | 0,6 / 0,3 / 0,5 КБ |
| `og-image.png` | 33 КБ, 1200×630, превью ссылки |
| `icons/` | 3 файла: `favicon.ico`, `icon-192.png`, `icon-512.png` |
| `screenshots/` | 32 файла (20 PNG 1600×900, 12 WebP, `print-form.png`) |
| `docs/` | 10 PDF, ~19,2 МБ: `stream-cad-presentation` (15 стр., 6 679 515 Б / 6,7 МБ), `gip-assistant-presentation` (20 стр., 3 427 260 Б / 3,4 МБ), `stream-cad-user-guide` (42 стр., 3 288 961 Б / 3,3 МБ, 28.12.2026), `karta-vozmozhnostey-sod_2026-12-29` (5 стр., 433 347 Б / 0,4 МБ, 29.12.2026), `kak-sobrat-graf-agenta_2026-12-29` (7 стр., 706 262 Б / 0,7 МБ, 29.12.2026), `stream-harness-philosophy` (5 стр., 317 223 Б / 0,3 МБ, 02.01.2027; исходник — `проект/материалы/stream-harness-philosophy_2027-01-02.html`, не копируется), `novoe-razdelenie-truda_2027-01-02` (11 стр., 563 099 Б / 0,5 МБ, 02.01.2027; исходник — `проект/материалы/novoe-razdelenie-truda_2027-01-02.html`, не копируется), `ai-agents-sod-user-guide_2026-12-27` (14 стр., 821 089 Б / 0,8 МБ, v1.2), `ai-institute-sod-admin-guide_2026-12-27` (24 стр., 1 093 690 Б / 1,1 МБ, v1.2), `api-agent-builder-reference_2026-12-27` (34 стр., 1 847 026 Б / 1,8 МБ, v1.2); 5 HTML-документов (`karta-vozmozhnostey-sod_2026-12-29.html`, `kak-sobrat-graf-agenta_2026-12-29.html`, `ai-agents-sod-user-guide_2026-12-27.html`, `ai-institute-sod-admin-guide_2026-12-27.html`, `api-agent-builder-reference_2026-12-27.html`); `docs/api/` — 3 YAML OpenAPI 3.1 (`sod-k7-agent-builder-openapi.yaml`, `gip-agent-gateway-tools-openapi.yaml`, `gip-bff-agent-builder-openapi.yaml`); `docs/diagrams/` — 8 SVG-схем (`d1-complex-map.svg`, `d1-complex-map-mobile.svg`, `d2-sod-architecture.svg`, `d2-sod-architecture-mobile.svg`, `d3-gip-architecture.svg`, `d3-gip-architecture-mobile.svg`, `d4-decision-path.svg`, `d4-decision-path-mobile.svg`; обновлены 27–28.12.2026); `fonts/` (2 woff2) |

## Не копировать

`README.md`, `DEPLOY.md`, `ТЗ_*`, `проект/`, `Онтология продукта/`, `Stream-cad/`, `GIP-Assistant/`,
`Презентация/`, `Руководство пользователя/`, `.work/`, `.dsh/`, `.git/`. `robots.txt` их не закрывает —
полагаться на него нельзя, просто не кладите их в корень сайта.

## Команда (rsync)

```bash
rsync -av --delete \
  index.html robots.txt sitemap.xml site.webmanifest og-image.png \
  icons screenshots docs \
  user@server:/var/www/landing/
```

`--delete` удаляет на сервере всё, чего нет в источниках: сначала прогоните с `--dry-run` и прочитайте
список удалений; если в `/var/www/landing/` есть чужие файлы — уберите `--delete`.
Вариант через git: `git pull` в клоне этого репозитория на сервере (`.gitignore` уже исключает исходники
продуктов и `.work/`), затем отдать наружу только пути из таблицы выше.

## nginx

```nginx
server {
    server_name landing.stream-cad.ru;
    root /var/www/landing;          # каталог из примера rsync
    index index.html;
    location / { try_files $uri $uri/ =404; }
    location = /site.webmanifest { default_type application/manifest+json; add_header Cache-Control "no-cache"; }
    location ~* ^/(docs|screenshots)/ { expires 30d; add_header Cache-Control "public"; access_log off; }
    location ~* \.(png|webp|ico)$      { expires 7d; access_log off; }
    gzip on;
    gzip_types text/html text/css application/javascript application/json application/xml image/svg+xml application/manifest+json;  # PDF уже сжаты — не сжимать
}
```

## Проверка после деплоя

- `/` открывается, в DevTools нет 404 по `icons/` и `screenshots/`.
- `/docs/stream-cad-presentation.pdf`, `/docs/gip-assistant-presentation.pdf`, `/docs/stream-harness-philosophy.pdf`, `/docs/novoe-razdelenie-truda_2027-01-02.pdf`, `/docs/karta-vozmozhnostey-sod_2026-12-29.pdf`, `/docs/kak-sobrat-graf-agenta_2026-12-29.pdf`, `/docs/stream-cad-user-guide.pdf`, `/docs/ai-agents-sod-user-guide_2026-12-27.pdf`, `/docs/ai-institute-sod-admin-guide_2026-12-27.pdf`, `/docs/api-agent-builder-reference_2026-12-27.pdf` — 200.
- `/docs/karta-vozmozhnostey-sod_2026-12-29.html`, `/docs/kak-sobrat-graf-agenta_2026-12-29.html`, `/docs/ai-agents-sod-user-guide_2026-12-27.html`, `/docs/ai-institute-sod-admin-guide_2026-12-27.html`, `/docs/api-agent-builder-reference_2026-12-27.html` — 200; `/docs/api/sod-k7-agent-builder-openapi.yaml`, `/docs/api/gip-agent-gateway-tools-openapi.yaml`, `/docs/api/gip-bff-agent-builder-openapi.yaml` — 200 (тип `application/yaml`/`text/yaml` или `application/octet-stream`); `/docs/diagrams/d1-complex-map.svg`, `/docs/diagrams/d1-complex-map-mobile.svg`, `/docs/diagrams/d2-sod-architecture.svg`, `/docs/diagrams/d2-sod-architecture-mobile.svg`, `/docs/diagrams/d3-gip-architecture.svg`, `/docs/diagrams/d3-gip-architecture-mobile.svg`, `/docs/diagrams/d4-decision-path.svg`, `/docs/diagrams/d4-decision-path-mobile.svg` — 200 (`image/svg+xml`); шрифты `/docs/fonts/golos-text-*.woff2` — 200.
- `/sitemap.xml` — 200; `/site.webmanifest` — 200 с типом `application/manifest+json`.
- `https://landing.stream-cad.ru/проект/` — **404** (служебные каталоги на сервер не попали).
- `og-image.png` открывается напрямую — превью в Telegram/WhatsApp.
- Страница читаема с выключенным JS: в DevTools (Settings → Debugger → Disable JavaScript) видны
  все секции и FAQ, ничего не «пропадает» (анимация появления висит только на классе `js`).
- На ширине 360 px нет горизонтального скролла: DevTools → устройство 360×740,
  `document.documentElement.scrollWidth === document.documentElement.clientWidth`.
- Синхронность FAQ с микроразметкой: число вопросов в `s9` = числу `Question` в JSON-LD `FAQPage`
  (проверяется `python3 scripts/check_faq_sync.py`; `<details>` вне `s9` в сверку не входят).
- CI зелёный: в GitHub Actions прогон `checks` по коммиту, который выложен, — все три job
  (`static`, `faq-sync`, `no-js`) прошли. Локально то же самое: `python3 scripts/check_links.py`,
  `python3 scripts/check_faq_sync.py`, `python3 scripts/check_no_js.py`.
