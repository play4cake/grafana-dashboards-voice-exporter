<p align="center"><img src="docs/banner.png" alt="voice-exporter" width="100%"></p>

<p align="center"><a href="#english">🇬🇧 English</a> · <a href="#russian">🇷🇺 Русский</a></p>

<p align="center">
  <a href="https://github.com/play4cake/grafana-dashboards-voice-exporter/releases"><img src="https://img.shields.io/github/v/tag/play4cake/grafana-dashboards-voice-exporter?label=release&amp;style=flat-square&amp;color=7cc4ff&amp;labelColor=231b4a" alt="Release"></a>
  <a href="https://github.com/play4cake/grafana-dashboards-voice-exporter/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/play4cake/grafana-dashboards-voice-exporter/ci.yml?branch=main&amp;label=CI&amp;style=flat-square&amp;labelColor=231b4a" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/play4cake/grafana-dashboards-voice-exporter?style=flat-square&amp;color=a99be0&amp;labelColor=231b4a" alt="License: MIT"></a>
  <img src="docs/badges/grafana.svg" alt="Grafana dashboard">
  <img src="docs/badges/prometheus.svg" alt="Prometheus exporter">
  <img src="docs/badges/voice.svg" alt="TeamSpeak 6 and Mumble">
  <img src="docs/badges/container-image.svg" alt="Docker and Podman">
  <img src="docs/badges/python.svg" alt="Python 3.9+, standard library only">
</p>

<a id="contents"></a>

## 📖 Contents · Содержание

| 🇬🇧 English | 🇷🇺 Русский |
| --- | --- |
| [🎧 voice-exporter](#english) | [🎧 voice-exporter](#russian) |
| [✨ What it shows](#en-what-it-shows) | [✨ Что показывает](#ru-what-it-shows) |
| [👀 Try the demo](#en-demo) | [👀 Посмотреть демо](#ru-demo) |
| [📦 What you need](#en-what-you-need) | [📦 Что нужно](#ru-what-you-need) |
| [🚀 1. Start the exporter](#en-exporter) | [🚀 1. Запустить экспортер](#ru-exporter) |
| [🔥 2. Add it to Prometheus](#en-prometheus) | [🔥 2. Добавить в Prometheus](#ru-prometheus) |
| [📊 3. Import the dashboard](#en-dashboard) | [📊 3. Импортировать дашборд](#ru-dashboard) |
| [🔒 Safety](#en-safety) | [🔒 Безопасность](#ru-safety) |
| [❓ Problems](#en-problems) | [❓ Если что-то не так](#ru-problems) |
| [📄 License](#en-license) | [📄 Лицензия](#ru-license) |

<a id="english"></a>

# 🎧 grafana-dashboards-voice-exporter

Who sits in voice every evening, who comes by for five minutes, and when is your server empty? This Grafana dashboard shows it for **TeamSpeak 6** and **Mumble**.

There are two parts: a small exporter that reads the logs of your servers, and a ready dashboard in English and Russian. Nothing is installed into TeamSpeak or Mumble, and no query passwords are needed.

<p align="center"><img src="docs/dashboard-en.png" alt="Voice servers dashboard" width="100%"></p>

<details>
<summary>📊 More: top users, length of sessions, table of users</summary>
<p align="center"><img src="docs/dashboard-users-en.png" alt="Users on the dashboard" width="100%"></p>
</details>

<details>
<summary>🎙️ The same dashboard for a Mumble server, and activity by hour</summary>
<p align="center"><img src="docs/dashboard-mumble-en.png" alt="Dashboard with a Mumble server chosen: totals, users online, who was in voice" width="100%"></p>
<p align="center"><img src="docs/dashboard-activity-en.png" alt="Activity by hour: connects and person-hours" width="100%"></p>
</details>

> The names on the pictures are invented, it is the [demo](#en-demo) from this repo.

<a id="en-what-it-shows"></a>
## ✨ What it shows

- 🟢 who is online now, on all servers at once
- 📅 who was in voice and when, as a timeline
- ⏱️ time in voice, number of sessions and average session for every user
- 📈 busy hours, and how long people usually stay
- 💾 the history stays even when TeamSpeak or Mumble deletes old logs

<p align="center"><img src="docs/how-it-works.png" alt="How it works: TeamSpeak and Mumble logs, the exporter, the state file, Prometheus, the Grafana dashboard, alert rules" width="100%"></p>

<details>
<summary>⏱️ How log lines become sessions</summary>
<p align="center"><img src="docs/sessions-from-logs.png" alt="Log lines of TeamSpeak and Mumble, the sessions made from them, four edge cases, the metrics" width="100%"></p>
</details>

<a id="en-demo"></a>
## 👀 Try the demo

Grafana with a week of invented data. You need only Docker:

```sh
git clone https://github.com/play4cake/grafana-dashboards-voice-exporter.git
cd grafana-dashboards-voice-exporter
docker compose -f demo/compose.yaml up -d --build
```

Open <http://localhost:3000>. The English dashboard opens first, the Russian one is under **Dashboards**. Is the port busy? Put `DEMO_PORT=3001` before the command. Remove everything: `docker compose -f demo/compose.yaml down -v`.

<a id="en-what-you-need"></a>
## 📦 What you need

- Prometheus and Grafana that already work
- Docker or Podman on the host with the voice servers, or just Python 3.9+
- the TeamSpeak log folder (files `tsserver_*.log`), or the Mumble folder with `mumble-server.sqlite`, or both

<a id="en-exporter"></a>
## 🚀 1. Start the exporter

```sh
cp .env.example .env
nano .env
docker compose up -d --build
curl -s http://127.0.0.1:9883/metrics | grep voip_up
```

In `.env` set the paths to your servers: `TS_LOGS` is the TeamSpeak log folder, `MUMBLE_DIR` is the folder with `mumble-server.sqlite`.

`voip_up 1` means the logs are readable.

<p align="center"><img src="docs/terminal-exporter.svg" alt="Animated terminal: start with docker compose, the log of the exporter, metrics of both servers and of one user, healthy" width="90%"><br><sub>Example data from the demo. A still frame: <a href="docs/terminal-exporter.png">terminal-exporter.png</a></sub></p>

Only TeamSpeak or only Mumble? Remove the other one from `compose.yaml`: one line in `command` and one in `volumes`. Two servers of the same kind? Add its folder to `volumes` and one more line to `command` with another name: `--ts=games=/ts-games`.

<details>
<summary>🦭 Podman (Quadlet)</summary>

The steps are at the top of [voice-exporter.container](deploy/quadlet/voice-exporter.container).
</details>

<details>
<summary>🦭 Podman compose</summary>

The same `compose.yaml`. `podman compose` runs docker-compose or podman-compose, whichever is installed. With docker-compose, start the Podman socket first:

```sh
systemctl enable --now podman.socket
```

With rootless Podman use this command instead:

```sh
systemctl --user enable --now podman.socket
```

Then build and start. The image is built by `podman build`, so the build does not depend on the provider:

```sh
cp .env.example .env
nano .env
podman build -t voice-exporter .
podman compose up -d
```

On a host with SELinux (Fedora, RHEL, Rocky) add `security_opt: ["label=disable"]` to the service in `compose.override.yaml`, or the exporter can't read the folders of the voice servers.
</details>

<details>
<summary>🐳 Docker without compose</summary>

```sh
docker build -t voice-exporter .
docker volume create voice-exporter-state
docker run -d --name voice-exporter --restart unless-stopped \
  --user 0:0 --read-only --cap-drop ALL --cap-add DAC_READ_SEARCH --security-opt no-new-privileges \
  -v /opt/teamspeak/logs:/ts-logs:ro -v /opt/mumble:/mumble:ro -v voice-exporter-state:/state \
  -p 127.0.0.1:9883:9883 \
  --health-cmd "wget -qO- http://127.0.0.1:9883/metrics | grep -q '^voip_up{.*} 1'" \
  --health-interval 30s --health-timeout 5s --health-retries 3 --health-start-period 30s \
  --log-opt max-size=2m --log-opt max-file=3 \
  voice-exporter --ts=teamspeak=/ts-logs --mumble=mumble=/mumble/mumble-server.sqlite
docker inspect -f '{{.State.Health.Status}}' voice-exporter
```

The last command prints `healthy` when the exporter can read at least one server.

Only TeamSpeak or only Mumble? Drop the other `-v` and its `--ts` / `--mumble` argument.
</details>

<details>
<summary>🦭 Podman without Quadlet</summary>

```sh
podman build -t localhost/voice-exporter .
podman run -d --name voice-exporter --restart unless-stopped \
  --user 0:0 --read-only --cap-drop ALL --cap-add DAC_READ_SEARCH --security-opt no-new-privileges \
  --security-opt label=disable \
  -v /opt/teamspeak/logs:/ts-logs:ro -v /opt/mumble:/mumble:ro -v voice-exporter-state:/state \
  -p 127.0.0.1:9883:9883 \
  --health-cmd "wget -qO- http://127.0.0.1:9883/metrics | grep -q '^voip_up{.*} 1'" \
  --health-interval 30s --health-timeout 5s --health-retries 3 --health-start-period 30s \
  localhost/voice-exporter --ts=teamspeak=/ts-logs --mumble=mumble=/mumble/mumble-server.sqlite
podman healthcheck run voice-exporter && echo healthy
```

`--restart` does not survive a reboot of the host by itself: use Quadlet for that, or enable `podman-restart.service`.
</details>

<details>
<summary>🐍 Without containers</summary>

One file, no packages to install:

```sh
python3 voice-exporter.py --listen 127.0.0.1 --state ./state.json --ts teamspeak=/opt/teamspeak/logs
```
</details>

<a id="en-prometheus"></a>
## 🔥 2. Add it to Prometheus

Copy the job from [scrape.yml](deploy/prometheus/scrape.yml) to `prometheus.yml` and reload Prometheus.

Is Prometheus in Docker? Then `127.0.0.1` is the Prometheus container itself. Connect the exporter to its network and use `voice-exporter:9883` as the target. Put this in `compose.override.yaml`, with the name of your network instead of `monitoring`:

```yaml
services:
  voice-exporter:
    networks: [monitoring]
networks:
  monitoring:
    external: true
```

Ready alerts are in [alerts.yml](deploy/prometheus/alerts.yml).

<a id="en-dashboard"></a>
## 📊 3. Import the dashboard

Grafana → **Dashboards** → **New** → **Import** → upload [voice-exporter-en.json](dashboards/voice-exporter-en.json). Then choose your Prometheus and a server at the top.

<a id="en-safety"></a>
## 🔒 Safety

- **The metrics have nicknames and the time when people are online.** The port is open only on `127.0.0.1`. Don't open it to the internet, and think twice before you make the dashboard public.
- The exporter only reads: the folders are mounted read-only, and it opens the Mumble database in read-only mode.
- The container is root inside, because these logs are closed for other users. Its only right is to read files (`DAC_READ_SEARCH`). This right is strong: somebody who breaks into the container could read other files of the host too.
- **Stricter, without root:** if you have one voice server, put the owner of its logs in `user:` (`9987:9987` for the TeamSpeak image, `10000:10000` for Mumble) and delete the `cap_add` line.
- IP addresses, messages and passwords don't get into the metrics.

<a id="en-problems"></a>
## ❓ Problems

- 🚫 **`voip_up 0`.** Wrong path, empty folder or no access. The reason is in `docker logs voice-exporter`.
- 📭 **The dashboard is empty.** Look at **Status → Target health** in Prometheus: the target must be `UP`.
- 🕰️ **The timeline is short.** It starts when Prometheus starts to collect the metrics. The totals count everything that is still in the logs.
- 👥 **`Nick [5]`.** Two users have the same nickname, so the exporter adds the id.
- 👤 **Somebody is online forever.** The voice server crashed and did not write the disconnect. It goes away after the next start of the server, but this time stays in the totals.

Tested with TeamSpeak 6, Mumble 1.5, Prometheus 3.17 and Grafana 13.2. TeamSpeak 3 was not tested.

Found a bug? Open an [issue](https://github.com/play4cake/grafana-dashboards-voice-exporter/issues), but remove nicknames and IP addresses from the logs.

<a id="en-license"></a>
## 📄 License

[MIT](LICENSE). Not affiliated with TeamSpeak, Mumble or Grafana Labs.

<p align="right"><a href="#contents">⬆️ Contents</a></p>

---

<a id="russian"></a>

# 🎧 grafana-dashboards-voice-exporter

Кто сидит в голосе каждый вечер, кто заходит на пять минут и когда на сервере пусто? Этот дашборд Grafana показывает это для **TeamSpeak 6** и **Mumble**.

Здесь две части: небольшой экспортер, который читает логи ваших серверов, и готовый дашборд на русском и английском. В TeamSpeak и Mumble ничего ставить не надо, пароли от query тоже не нужны.

<p align="center"><img src="docs/dashboard-ru.png" alt="Дашборд голосовых серверов" width="100%"></p>

<details>
<summary>📊 Ещё: кто больше сидит, длительность сессий, таблица пользователей</summary>
<p align="center"><img src="docs/dashboard-users-ru.png" alt="Пользователи на дашборде" width="100%"></p>
</details>

<details>
<summary>🎙️ Тот же дашборд для сервера Mumble и активность по часам</summary>
<p align="center"><img src="docs/dashboard-mumble-ru.png" alt="Дашборд, выбран сервер Mumble: итоги, онлайн, кто был в голосе" width="100%"></p>
<p align="center"><img src="docs/dashboard-activity-ru.png" alt="Активность по часам: подключения и человеко-часы" width="100%"></p>
</details>

> Имена на картинках выдуманы, это [демо](#ru-demo) из этого репозитория.

<a id="ru-what-it-shows"></a>
## ✨ Что показывает

- 🟢 кто сейчас онлайн, сразу по всем серверам
- 📅 кто и когда был в голосе, на шкале времени
- ⏱️ время в голосе, число сессий и среднюю сессию каждого пользователя
- 📈 в какие часы людно и сколько обычно сидят
- 💾 история остаётся, даже когда TeamSpeak или Mumble удаляет старые логи

<p align="center"><img src="docs/how-it-works.png" alt="Как работает: логи TeamSpeak и Mumble, экспортер, файл состояния, Prometheus, дашборд Grafana, правила алертов" width="100%"><br><sub>Схема (подписи на английском)</sub></p>

<details>
<summary>⏱️ Как строки лога становятся сессиями</summary>
<p align="center"><img src="docs/sessions-from-logs.png" alt="Строки логов TeamSpeak и Mumble, сессии из них, четыре особых случая, метрики" width="100%"></p>
</details>

<a id="ru-demo"></a>
## 👀 Посмотреть демо

Grafana с неделей выдуманных данных. Нужен только Docker:

```sh
git clone https://github.com/play4cake/grafana-dashboards-voice-exporter.git
cd grafana-dashboards-voice-exporter
docker compose -f demo/compose.yaml up -d --build
```

Откройте <http://localhost:3000>. Сначала откроется английский дашборд, русский лежит в разделе **Dashboards**. Порт занят? Поставьте перед командой `DEMO_PORT=3001`. Удалить всё: `docker compose -f demo/compose.yaml down -v`.

<a id="ru-what-you-need"></a>
## 📦 Что нужно

- уже работающие Prometheus и Grafana
- Docker или Podman на хосте с голосовыми серверами, или просто Python 3.9+
- папка логов TeamSpeak (файлы `tsserver_*.log`) или папка Mumble с `mumble-server.sqlite`, можно обе

<a id="ru-exporter"></a>
## 🚀 1. Запустить экспортер

```sh
cp .env.example .env
nano .env
docker compose up -d --build
curl -s http://127.0.0.1:9883/metrics | grep voip_up
```

В `.env` укажите пути к вашим серверам: `TS_LOGS` для папки логов TeamSpeak, `MUMBLE_DIR` для папки с `mumble-server.sqlite`.

`voip_up 1` значит, что логи читаются.

<p align="center"><img src="docs/terminal-exporter.svg" alt="Анимированный терминал: запуск через docker compose, лог экспортера, метрики обоих серверов и одного пользователя, healthy" width="90%"><br><sub>Данные из демо, вымышленные. Статичный кадр: <a href="docs/terminal-exporter.png">terminal-exporter.png</a></sub></p>

Только TeamSpeak или только Mumble? Уберите второй из `compose.yaml`: одну строку в `command` и одну в `volumes`. Два сервера одного вида? Добавьте его папку в `volumes` и ещё одну строку в `command` с другим именем: `--ts=games=/ts-games`.

<details>
<summary>🦭 Podman (Quadlet)</summary>

Шаги описаны в начале файла [voice-exporter.container](deploy/quadlet/voice-exporter.container).
</details>

<details>
<summary>🦭 Podman compose</summary>

Тот же `compose.yaml`. `podman compose` запускает docker-compose или podman-compose, смотря что установлено. Для docker-compose сначала включите сокет Podman:

```sh
systemctl enable --now podman.socket
```

Если Podman запущен без root, вместо этого нужна такая команда:

```sh
systemctl --user enable --now podman.socket
```

Потом соберите и запустите. Образ собирает `podman build`, поэтому сборка не зависит от провайдера:

```sh
cp .env.example .env
nano .env
podman build -t voice-exporter .
podman compose up -d
```

На хосте с SELinux (Fedora, RHEL, Rocky) добавьте сервису `security_opt: ["label=disable"]` в `compose.override.yaml`, иначе экспортер не прочитает папки голосовых серверов.
</details>

<details>
<summary>🐳 Docker без compose</summary>

```sh
docker build -t voice-exporter .
docker volume create voice-exporter-state
docker run -d --name voice-exporter --restart unless-stopped \
  --user 0:0 --read-only --cap-drop ALL --cap-add DAC_READ_SEARCH --security-opt no-new-privileges \
  -v /opt/teamspeak/logs:/ts-logs:ro -v /opt/mumble:/mumble:ro -v voice-exporter-state:/state \
  -p 127.0.0.1:9883:9883 \
  --health-cmd "wget -qO- http://127.0.0.1:9883/metrics | grep -q '^voip_up{.*} 1'" \
  --health-interval 30s --health-timeout 5s --health-retries 3 --health-start-period 30s \
  --log-opt max-size=2m --log-opt max-file=3 \
  voice-exporter --ts=teamspeak=/ts-logs --mumble=mumble=/mumble/mumble-server.sqlite
docker inspect -f '{{.State.Health.Status}}' voice-exporter
```

Последняя команда печатает `healthy`, когда экспортер может прочитать хотя бы один сервер.

Только TeamSpeak или только Mumble? Уберите лишний `-v` и его аргумент `--ts` / `--mumble`.
</details>

<details>
<summary>🦭 Podman без Quadlet</summary>

```sh
podman build -t localhost/voice-exporter .
podman run -d --name voice-exporter --restart unless-stopped \
  --user 0:0 --read-only --cap-drop ALL --cap-add DAC_READ_SEARCH --security-opt no-new-privileges \
  --security-opt label=disable \
  -v /opt/teamspeak/logs:/ts-logs:ro -v /opt/mumble:/mumble:ro -v voice-exporter-state:/state \
  -p 127.0.0.1:9883:9883 \
  --health-cmd "wget -qO- http://127.0.0.1:9883/metrics | grep -q '^voip_up{.*} 1'" \
  --health-interval 30s --health-timeout 5s --health-retries 3 --health-start-period 30s \
  localhost/voice-exporter --ts=teamspeak=/ts-logs --mumble=mumble=/mumble/mumble-server.sqlite
podman healthcheck run voice-exporter && echo healthy
```

Сам по себе `--restart` перезагрузку хоста не переживает: для этого есть Quadlet или служба `podman-restart.service`.
</details>

<details>
<summary>🐍 Без контейнеров</summary>

Один файл, пакеты ставить не нужно:

```sh
python3 voice-exporter.py --listen 127.0.0.1 --state ./state.json --ts teamspeak=/opt/teamspeak/logs
```
</details>

<a id="ru-prometheus"></a>
## 🔥 2. Добавить в Prometheus

Скопируйте задание из [scrape.yml](deploy/prometheus/scrape.yml) в `prometheus.yml` и перечитайте конфиг Prometheus.

Prometheus в Docker? Тогда `127.0.0.1` для него означает сам контейнер Prometheus. Подключите экспортер к его сети и укажите цель `voice-exporter:9883`. Для этого создайте `compose.override.yaml` и впишите имя своей сети вместо `monitoring`:

```yaml
services:
  voice-exporter:
    networks: [monitoring]
networks:
  monitoring:
    external: true
```

Готовые алерты лежат в [alerts.yml](deploy/prometheus/alerts.yml).

<a id="ru-dashboard"></a>
## 📊 3. Импортировать дашборд

Grafana → **Dashboards** → **New** → **Import** → загрузите [voice-exporter-ru.json](dashboards/voice-exporter-ru.json). Потом выберите вверху свой Prometheus и сервер.

<a id="ru-safety"></a>
## 🔒 Безопасность

- **В метриках есть ники и время, когда люди онлайн.** Порт открыт только на `127.0.0.1`. Не открывайте его в интернет и хорошо подумайте, прежде чем делать дашборд публичным.
- Экспортер только читает: папки подключены без права записи, база Mumble открывается в режиме чтения.
- Внутри контейнера root, потому что эти логи закрыты для других пользователей. Из прав у него только чтение файлов (`DAC_READ_SEARCH`). Это сильное право: тот, кто взломает контейнер, сможет прочитать и другие файлы хоста.
- **Строже, без root:** если голосовой сервер один, укажите в `user:` владельца его логов (`9987:9987` для образа TeamSpeak, `10000:10000` для Mumble) и удалите строку `cap_add`.
- IP-адреса, сообщения и пароли в метрики не попадают.

<a id="ru-problems"></a>
## ❓ Если что-то не так

- 🚫 **`voip_up 0`.** Неверный путь, пустая папка или нет доступа. Причина видна в `docker logs voice-exporter`.
- 📭 **Дашборд пустой.** Откройте в Prometheus **Status → Target health**: цель должна быть `UP`.
- 🕰️ **Шкала времени короткая.** Она начинается с момента, когда Prometheus стал собирать метрики. Итоги считаются по всему, что ещё осталось в логах.
- 👥 **`Ник [5]`.** У двух пользователей одинаковый ник, поэтому экспортер добавляет id.
- 👤 **Кто-то онлайн вечно.** Голосовой сервер упал и не записал выход. Это пройдёт после следующего запуска сервера, но в итогах это время останется.

Проверено с TeamSpeak 6, Mumble 1.5, Prometheus 3.17 и Grafana 13.2. С TeamSpeak 3 не проверялось.

Нашли ошибку? Создайте [issue](https://github.com/play4cake/grafana-dashboards-voice-exporter/issues), но уберите из логов ники и IP-адреса.

<a id="ru-license"></a>
## 📄 Лицензия

[MIT](LICENSE). Проект не связан с TeamSpeak, Mumble и Grafana Labs.

<p align="right"><a href="#contents">⬆️ Содержание</a></p>
