# Выкладка лендинга

Статический сайт: `index.html` (CSS и JS встроены, внешних зависимостей нет). Цель — https://landing.stream-cad.ru/.

## Копировать (только это)

| Путь | Состав |
| --- | --- |
| `index.html` | 95 КБ, вся страница |
| `robots.txt`, `sitemap.xml`, `site.webmanifest` | 0,6 / 0,3 / 0,5 КБ |
| `og-image.png` | 33 КБ, 1200×630, превью ссылки |
| `icons/` | 3 файла: `favicon.ico`, `icon-192.png`, `icon-512.png` |
| `screenshots/` | 13 файлов (PNG 1600×900, WebP, `print-form.png`) |
| `docs/` | 4 PDF, 9,6 МБ: `stream-cad-presentation`, `gip-assistant-presentation`, `stream-cad-user-guide`, `stream-harness-philosophy` |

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
- `/docs/stream-cad-presentation.pdf`, `/docs/gip-assistant-presentation.pdf`, `/docs/stream-harness-philosophy.pdf` — 200.
- `/sitemap.xml` — 200; `/site.webmanifest` — 200 с типом `application/manifest+json`.
- `https://landing.stream-cad.ru/проект/` — **404** (служебные каталоги на сервер не попали).
- `og-image.png` открывается напрямую — превью в Telegram/WhatsApp.
