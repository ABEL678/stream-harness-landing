# Деплой лендинга: GitHub Actions → свой сервер

Автоматическая выкладка статики лендинга на сервер **217.28.221.254** по push в `main`
(и вручную через `workflow_dispatch`). Workflow: [`.github/workflows/deploy.yml`](../.github/workflows/deploy.yml).

Целевой каталог: `/var/www/stream-harness-landing` — **симлинк** на каталог релиза
`/var/www/releases/stream-harness-landing-<sha>`, который отдаёт nginx.
Сервер одновременно обслуживает SOD-project: его конфиги и сервисы этот деплой не затрагивает —
работает только в `/var/www/releases/` и на симлинке `/var/www/stream-harness-landing`.

## Что публикуется

Только белый список файлов (он же список в `rsync`):

`index.html`, `robots.txt`, `sitemap.xml`, `site.webmanifest`, `og-image.png`, `icons/`, `screenshots/`, `docs/`.

Решения по спорным путям:

- **`docs/` — публикуется.** В `index.html` есть ссылки на все 4 PDF из `docs/`
  (`stream-cad-presentation.pdf`, `gip-assistant-presentation.pdf`, `stream-cad-user-guide.pdf`,
  `stream-harness-philosophy.pdf`). Их убирать нельзя: кнопки «презентация»/«руководство» на странице
  перестанут работать. Суммарно ~9,6 МБ; PDF уже сжаты, gzip для них в nginx не нужен.
- **`screenshots/` — публикуется целиком.** Страница ссылается на `.webp`-версии и `print-form.png`;
  лежащие рядом `.png`-дубли не используются страницей, но занимают ~1 МБ и оставлены, чтобы не
  ломать будущие правки страницы и `scripts/check_links.py` (он сверяет ссылки по репозиторию).
- **Не публикуется** (исключено белым списком и дополнительно `--exclude`): `.git/`, `.github/`,
  `.work/`, `.dsh/`, `.expert-routing/`, `node_modules/`, `.lighthouseci/`, `*.log`, `*.tmp`,
  `проект/`, `Онтология продукта/`, `Stream-cad/`, `GIP-Assistant/`, `Презентация/`,
  `Руководство пользователя/`, `ТЗ_*`, `README.md`, `DEPLOY.md`, `deploy/`, `scripts/`.
  `scripts/` — только CI-проверки, наружу не нужны. `Презентация/slides.html` сознательно не
  попадает на сервер (исходник презентации, не часть сайта).

## Секреты GitHub

Settings → Secrets and variables → Actions → **New repository secret**. Только имена, значения — у владельца.

| Секрет | Обязателен | Что положить |
| --- | --- | --- |
| `SSH_HOST` | нет | IP сервера: `217.28.221.254`. Если не задан — workflow берёт этот же IP по умолчанию |
| `SSH_USER` | **да** | пользователь деплоя (SSH-вход по ключу, право писать в `/var/www/releases`) |
| `SSH_KEY` | **да** | приватный SSH-ключ целиком, вместе со строками `-----BEGIN/END OPENSSH PRIVATE KEY-----` |
| `SSH_HOSTS` | нет (настоятельно рекомендуется) | содержимое `known_hosts`: строки ключей сервера. Без него workflow делает `ssh-keyscan` без проверки и печатает предупреждение |
| `SSH_PORT` | нет | порт SSH, по умолчанию `22` |

Как получить значения:

```bash
# ключ деплоя (на своей машине)
ssh-keygen -t ed25519 -C github-landing-deploy -f landing_deploy -N ""
# публичную часть — в authorized_keys пользователя деплоя на сервере:
cat landing_deploy.pub >> ~deploy/.ssh/authorized_keys
# секрет SSH_KEY — содержимое landing_deploy (весь файл)
# секрет SSH_HOSTS — ключи сервера:
ssh-keyscan -p 22 217.28.221.254
```

Значений в репозитории нет и быть не должно: workflow читает только `secrets.*`.

## Первичная подготовка на сервере (один раз, руками)

Выполняет владелец сервера; workflow сам ничего не создаёт, кроме каталога релиза.

```bash
# 1. дерево релизов
sudo mkdir -p /var/www/releases
sudo chown deploy:www-data /var/www/releases      # deploy = SSH_USER, www-data — группа nginx
sudo chmod 755 /var/www/releases                  # nginx должен входить и читать

# 2. если на месте симлинка уже лежит настоящий каталог от старой ручной выкладки —
#    отодвинуть его (имя на выбор), он мешает атомарной подмене:
[ -d /var/www/stream-harness-landing ] && [ ! -L /var/www/stream-harness-landing ] \
  && sudo mv /var/www/stream-harness-landing /var/www/stream-harness-landing.old

# 3. проверить, что пользователь деплоя пишет в releases и читает своё:
sudo -u deploy touch /var/www/releases/.probe && rm /var/www/releases/.probe
```

Первый симлинк создаст сам workflow при первом деплое. Если нужно поставить его руками
(например, до первого push в `main`):

```bash
sudo ln -sfn /var/www/releases/stream-harness-landing-<sha> /var/www/stream-harness-landing.new
sudo mv -Tf /var/www/stream-harness-landing.new /var/www/stream-harness-landing
readlink /var/www/stream-harness-landing
```

Требуется Linux с GNU `coreutils` (`readlink -f`, `mv -T`) и GNU `find` (`-printf`) — есть в Debian/Ubuntu.

## nginx

Добавить **отдельный** файл конфигурации (например `/etc/nginx/sites-available/stream-harness-landing.conf`),
не править конфиги SOD-project:

```nginx
server {
    listen 80;
    server_name landing.stream-cad.ru;

    root /var/www/stream-harness-landing;
    index index.html;

    location / { try_files $uri $uri/ =404; }

    # manifest получает правильный MIME-тип в проверяемом nginx (в Ubuntu по умолчанию не всегда)
    location = /site.webmanifest {
        default_type application/manifest+json;
        add_header Cache-Control "no-cache";
    }
    location ~* ^/(docs|screenshots)/ { expires 30d; add_header Cache-Control "public"; access_log off; }
    location ~* \.(png|webp|ico)$     { expires 7d; access_log off; }

    gzip on;
    gzip_types text/html text/css application/javascript application/json application/xml image/svg+xml application/manifest+json;
    # PDF уже сжаты — не включать их в gzip_types
}
```

**Оговорка про S2.** Сниппет выше — только статика лендинга (проверка до ввода сервиса формы
`stream-forms`), прокси формы в нём нет. Когда S2 будет введён, финальный `server`-блок берётся из
репозитория `stream-forms` — `deploy/nginx-landing.conf`, вместе с
`location /api/early-access/ { proxy_pass http://127.0.0.1:8030; … }`. Тогда конфиг из этого README
не дублировать: единственный источник — `nginx-landing.conf`; при деплое сверить пути (`root` на
симлинк релиза) и имена env сервиса по `deploy/`-комплекту `stream-forms`.

Подключить (`ln -s` в `sites-enabled` или `include` в основной конфиг), затем `nginx -t && systemctl reload nginx`.
HTTPS (сертификат на `landing.stream-cad.ru`) — как у остальных сайтов сервера; в конфиг выше его добавить
до включения публичного DNS или после выпуска сертификата.

## Проверка до переключения DNS

С сервера (или по SSH), пока `landing.stream-cad.ru` ещё не смотрит на этот IP:

```bash
curl -sS -o /dev/null -w '%{http_code}\n' -H "Host: landing.stream-cad.ru" http://127.0.0.1/
curl -sS -H "Host: landing.stream-cad.ru" http://127.0.0.1/ | head -n 5
curl -sS -o /dev/null -w '%{http_code}\n' -H "Host: landing.stream-cad.ru" http://127.0.0.1/docs/stream-cad-presentation.pdf
curl -sS -o /dev/null -w '%{http_code}\n' -H "Host: landing.stream-cad.ru" http://127.0.0.1/icons/favicon.ico
```

Ожидается `200` на всех; `/проект/` отдаёт `404` (служебные каталоги не попали). Проверку `curl`
с Host-заголовком workflow выполняет и сам в шаге «Проверить результат», с предупреждением, если nginx
ещё не настроен — деплой из-за этого не падает.

Снаружи, не дожидаясь DNS: `curl --resolve landing.stream-cad.ru:80:217.28.221.254 http://landing.stream-cad.ru/`
(для HTTPS — `--resolve landing.stream-cad.ru:443:217.28.221.254`).

## Как устроена атомарность и ротация

1. `rsync` заливает белый список в **новый** каталог `/var/www/releases/stream-harness-landing-<sha>`
   (`--delete`, права нормализуются `--chmod=D755,F644`). Живой сайт в это время не меняется.
2. Затем атомарная подмена симлинка: временный симлинк `…/stream-harness-landing.new.<pid>` в том же
   `/var/www` + `mv -Tf` (одна операция `rename(2)`). nginx видит либо старую, либо новую версию, не смесь.
3. После переключения — ротация: остаются последние **5** релизов по времени, лишние удаляются;
   текущий релиз не удаляется, даже если он старше по времени.
4. Упавший `rsync` оставляет недоделанный каталог релиза, но симлинк не переключает — сайт жив;
   повторный запуск того же коммита дозавершает каталог (rsync идемпотентен).
5. `concurrency: deploy-landing` — деплои идут строго по очереди, идущий деплой не отменяется.

## Откат

Симлинк всегда указывает на конкретный релиз, поэтому откат — это переключение симлинка на предыдущий
релиз (мгновенно, без пересборки):

```bash
ls -lt /var/www/releases | head            # список релизов, свежий сверху
# switch на нужный релиз:
sudo ln -sfn /var/www/releases/stream-harness-landing-<нужный-sha> /var/www/stream-harness-landing.new
sudo mv -Tf /var/www/stream-harness-landing.new /var/www/stream-harness-landing
readlink /var/www/stream-harness-landing   # проверить
curl -sS -o /dev/null -w '%{http_code}\n' -H "Host: landing.stream-cad.ru" http://127.0.0.1/
```

Откат через Actions: в старом успешном прогоне `deploy` для нужного коммита нажать **Re-run jobs** —
прогон пересоберёт релиз того же `sha` из того же коммита.

## Проверка правок перед пушем в main

- YAML провалидирован `python -c "import yaml; yaml.safe_load(open('.github/workflows/deploy.yml'))"`.
- Локально workflow не запустить (нужны секреты и сервер) — первый прогон делать после настройки секретов
  и первичной подготовки сервера, затем проверить `curl -H "Host: …" http://127.0.0.1/`.
- `actionlint`/`yamllint` в окружении разработчика не установлены; при желании — `actionlint .github/workflows/deploy.yml`.

## Связанные файлы

- [`.github/workflows/deploy.yml`](../.github/workflows/deploy.yml) — сам деплой.
- [`.github/workflows/checks.yml`](../.github/workflows/checks.yml) — проверки статики (идут на push в main отдельно).
- `DEPLOY.md` — описание ручной выкладки с более старым путём `/var/www/landing`; после включения
  workflow актуальна эта инструкция, старый файл оставлен как история.
