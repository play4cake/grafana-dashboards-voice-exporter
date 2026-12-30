#!/usr/bin/env python3
"""EN: voice-exporter: statistics of TeamSpeak 6 and Mumble servers for Prometheus.

   Who was there, how many times, for how long, and who is in voice right now. It only reads files:

     TeamSpeak  log files tsserver_<start time>_N.log, lines
                "client connected 'Nick'(id:N)" and "client disconnected 'Nick'(id:N)".
                Every start of the server has its own files. Sessions that were not closed there
                end with the last event of that start.
     Mumble     the server log inside mumble-server.sqlite (table slog, kept for "logdays" days), lines
                "<session:Nick(id)> Authenticated" and "<session:Nick(id)> Connection closed".
                Connections without a login (port scanners) are not counted.

   Both servers write these times in UTC. Finished sessions are kept in the state file, so the numbers
   do not go back when old logs are deleted. If the server stops without a disconnect in the log, the
   session ends at the moment when the exporter saw the user for the last time.

   Metrics (server = your label, user = last known nickname):
     voip_up{server}                                  1 = the logs were read
     voip_users_online{server}                        users online now
     voip_unique_users{server}                        different users, all time
     voip_last_event_timestamp_seconds{server}        last connect or disconnect
     voip_user_online{server,user}                    1 or 0
     voip_user_sessions_total{server,user}            number of sessions
     voip_user_session_seconds_total{server,user}     time in voice, the current session is included
     voip_user_first_seen_timestamp_seconds{server,user}
     voip_user_last_seen_timestamp_seconds{server,user}
     voip_session_duration_seconds{server}            histogram of finished sessions

   Run:
     voice-exporter.py --state /state/state.json --ts teamspeak=/ts-logs --mumble mumble=/mumble/mumble-server.sqlite
     voice-exporter.py --once ...                     print the metrics and exit
RU: voice-exporter: статистика серверов TeamSpeak 6 и Mumble для Prometheus.

   Кто был, сколько раз, как долго и кто сейчас в голосе. Программа только читает файлы:

     TeamSpeak  файлы журнала tsserver_<время запуска>_N.log, строки
                "client connected 'Nick'(id:N)" и "client disconnected 'Nick'(id:N)".
                У каждого запуска сервера свои файлы. Сессии, которые там не закрыты,
                заканчиваются последним событием этого запуска.
     Mumble     журнал сервера внутри mumble-server.sqlite (таблица slog, хранится "logdays" дней), строки
                "<session:Nick(id)> Authenticated" и "<session:Nick(id)> Connection closed".
                Подключения без входа (сканеры портов) не считаются.

   Оба сервера пишут это время в UTC. Завершённые сессии хранятся в файле состояния, поэтому числа
   не уменьшаются, когда старые журналы удаляются. Если сервер остановился без отключения в журнале,
   сессия заканчивается в момент, когда экспортёр последний раз видел пользователя.

   Метрики (server = ваша метка, user = последний известный ник):
     voip_up{server}                                  1 = журналы прочитаны
     voip_users_online{server}                        пользователей онлайн сейчас
     voip_unique_users{server}                        разных пользователей за всё время
     voip_last_event_timestamp_seconds{server}        последнее подключение или отключение
     voip_user_online{server,user}                    1 или 0
     voip_user_sessions_total{server,user}            число сессий
     voip_user_session_seconds_total{server,user}     время в голосе, включая текущую сессию
     voip_user_first_seen_timestamp_seconds{server,user}
     voip_user_last_seen_timestamp_seconds{server,user}
     voip_session_duration_seconds{server}            гистограмма завершённых сессий

   Запуск:
     voice-exporter.py --state /state/state.json --ts teamspeak=/ts-logs --mumble mumble=/mumble/mumble-server.sqlite
     voice-exporter.py --once ...                     вывести метрики и выйти
"""
import argparse, calendar, http.server, json, os, re, signal, sqlite3, sys, threading, time

BUCKETS = [60, 300, 900, 1800, 3600, 7200, 14400, 28800]
TS_LINE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\.\d+\|\w+\s*\|VirtualServer(?:Base)?\s*\|\s*\d+\s*\|"
                     r"client (?:(connected) '(.*)'\(id:(\d+)\)|"
                     # EN: everything after "reason" is written by the user, so stop at the first match
                     # RU: всё после "reason" пишет пользователь, поэтому останавливаемся на первом совпадении
                     r"(disconnected) '(.*?)'\(id:(\d+)\)(?= reason |\s*$))")
TS_FILE = re.compile(r"^tsserver_(\d{4}-\d\d-\d\d__\d\d_\d\d_\d\d\.\d+)_\d+\.log$")
MB_USER = re.compile(r"^<(\d+):(.*)\((-?\d+)\)> (Authenticated|Connection closed)")


def ts(s):
    return calendar.timegm(time.strptime(s, "%Y-%m-%d %H:%M:%S"))


def esc(v):
    return str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")


class Source:
    """EN: Turns events into sessions. Event: (time, "start" or "end", session key, user key, nickname).
    RU: Превращает события в сессии. Событие: (время, "start" или "end", ключ сессии, ключ пользователя, ник).
    """

    def __init__(self, server):
        self.server = server
        self.ok = 0
        self.last_event = 0
        self.closed = []      # (user key, nickname, start, end) · (ключ пользователя, ник, начало, конец)
        self.open = {}        # session key -> (user key, nickname, start) · ключ сессии -> (ключ пользователя, ник, начало)

    def sessions_from(self, runs):
        # EN: runs: one list of events for every start of the server, oldest first
        # RU: runs: по одному списку событий на каждый запуск сервера, сначала старые
        closed, open_ = [], {}
        for i, events in enumerate(runs):
            cur, again = {}, {}
            last = 0
            for t, kind, sk, uk, nick in events:
                # EN: only real users count as the last event, not connections without a login
                # RU: последним событием считаются только настоящие пользователи, а не подключения без входа
                if kind == "start" or sk in cur:
                    last = max(last, t)
                if kind == "start":
                    # EN: a second connection of the same user: one session until both are closed
                    # RU: второе подключение того же пользователя: одна сессия, пока не закрыты оба
                    if sk in cur:
                        again[sk] = again.get(sk, 0) + 1
                    else:
                        cur[sk] = (uk, nick, t)
                elif kind == "end" and again.get(sk):
                    again[sk] -= 1
                elif kind == "end" and sk in cur:
                    u, n, st = cur.pop(sk)
                    closed.append((u, nick or n, st, t))
            if i < len(runs) - 1:
                for u, n, st in cur.values():  # the server was restarted · сервер перезапустили
                    closed.append((u, n, st, max(last, st)))
            else:
                open_ = cur
            self.last_event = max(self.last_event, last)
        return closed, open_


class TeamSpeak(Source):
    def __init__(self, server, logdir):
        super().__init__(server)
        self.dir = logdir
        self.cache = {}  # file name -> ((size, mtime), [events]) · имя файла -> ((размер, mtime), [события])

    def read(self):
        runs = {}
        names = sorted(os.listdir(self.dir))
        seen = set()
        for n in names:
            m = TS_FILE.match(n)
            if not m:
                continue
            p = os.path.join(self.dir, n)
            st = os.stat(p)
            sig = (st.st_size, int(st.st_mtime))
            seen.add(n)
            if n not in self.cache or self.cache[n][0] != sig:
                ev = []
                with open(p, encoding="utf-8", errors="replace") as f:
                    for line in f:
                        r = TS_LINE.match(line)
                        if r:
                            kind = "start" if r.group(2) else "end"
                            nick, dbid = (r.group(3), r.group(4)) if r.group(2) else (r.group(6), r.group(7))
                            ev.append((ts(r.group(1)), kind, dbid, "ts:" + dbid, nick))
                self.cache[n] = (sig, ev)
            runs.setdefault(m.group(1), []).extend(self.cache[n][1])
        for n in list(self.cache):
            if n not in seen:
                del self.cache[n]
        if not runs:
            raise FileNotFoundError(f"no tsserver_*.log in {self.dir}")
        # EN: by time only: events of one second stay in the order of the log
        # RU: только по времени: события одной секунды остаются в порядке журнала
        ordered = [sorted(runs[k], key=lambda e: e[0]) for k in sorted(runs)]
        return self.sessions_from(ordered)


class Mumble(Source):
    def __init__(self, server, db):
        super().__init__(server)
        self.db = db

    def read(self):
        con = sqlite3.connect(f"file:{self.db}?mode=ro", uri=True, timeout=5)
        try:
            rows = con.execute("SELECT msgtime, msg FROM slog ORDER BY msgtime, rowid").fetchall()
        finally:
            con.close()
        runs, cur = [], []
        for mt, msg in rows:
            try:
                t = ts(str(mt)[:19])
            except ValueError:
                continue
            if msg.startswith("Server listening") or msg.startswith("Stopped"):
                if cur:
                    runs.append(cur)
                cur = []
                continue
            r = MB_USER.match(msg)
            if not r:
                continue
            sess, nick, uid = r.group(1), r.group(2), r.group(3)
            uk = "mb:" + (uid if uid != "-1" else "guest:" + nick)
            cur.append((t, "start" if r.group(4) == "Authenticated" else "end", sess, uk, nick))
        runs.append(cur)
        return self.sessions_from(runs)


class Exporter:
    def __init__(self, sources, state_path, save=True):
        self.sources, self.state_path, self.save = sources, state_path, save
        # EN: (server, user key, start) -> last time the session was open
        # RU: (сервер, ключ пользователя, начало) -> когда сессия последний раз была открыта
        self.seen = {}
        # EN: server -> (time, open sessions) of the last good read
        # RU: сервер -> (время, открытые сессии) последнего удачного чтения
        self.last = {}
        self.lock = threading.Lock()
        self.body = b""
        # EN: server -> {"sessions": {"user|start": [user, nick, start, end]}}
        # RU: сервер -> {"sessions": {"user|start": [user, nick, start, end]}}
        self.state = {}
        try:
            with open(state_path, encoding="utf-8") as f:
                self.state = json.load(f)
        except FileNotFoundError:
            pass
        except ValueError as e:
            print(f"{state_path} is damaged ({e}), starting a new one", file=sys.stderr, flush=True)
            if save:
                os.replace(state_path, state_path + ".damaged")

    def collect(self):
        L = []

        def g(name, help_, rows, typ="gauge"):
            L.append(f"# HELP {name} {help_}")
            L.append(f"# TYPE {name} {typ}")
            for lab, v in rows:
                L.append(f"{name}{{{lab}}} {v}")

        now = int(time.time())
        fams = {k: [] for k in ("up", "online", "uonline", "usess", "usec", "first", "last", "uniq", "lastev")}
        hist = []
        changed = False
        for src in self.sources:
            st = self.state.setdefault(src.server, {"sessions": {}})
            try:
                closed, open_ = src.read()
                src.ok, at = 1, now
                self.last[src.server] = (now, open_)
                for u, _, a in open_.values():
                    self.seen[src.server, u, a] = now
            # EN: logs are not readable: keep showing what we have
            # RU: журналы не читаются: показываем то, что есть
            except Exception as e:
                print(f"{src.server}: {e!r}", file=sys.stderr, flush=True)
                src.ok, closed = 0, []
                at, open_ = self.last.get(src.server, (now, {}))
            for u, n, a, b in closed:
                k = f"{u}|{a}"
                # EN: the counters must never go back: Prometheus would take it for a restart and draw a huge jump
                # RU: счётчики не должны уменьшаться: Prometheus примет это за перезапуск и нарисует огромный скачок
                b = max(b, self.seen.pop((src.server, u, a), 0))
                if k not in st["sessions"]:
                    st["sessions"][k] = [u, n, a, b]
                    changed = True
            S = f'server="{esc(src.server)}"'
            # EN: user_key -> [nick, sessions, seconds, first, last, online]
            # RU: user_key -> [ник, сессии, секунды, первый раз, последний раз, онлайн]
            users = {}
            durs = []
            for u, n, a, b in sorted(st["sessions"].values(), key=lambda x: x[2]):
                d = users.setdefault(u, [n, 0, 0, a, b, 0])
                d[0] = n
                d[1] += 1
                d[2] += max(0, b - a)
                d[3] = min(d[3], a)
                d[4] = max(d[4], b)
                durs.append(max(0, b - a))
            for u, n, a in open_.values():
                d = users.setdefault(u, [n, 0, 0, a, at, 0])
                d[0] = n
                d[1] += 1
                d[2] += max(0, at - a)
                d[3] = min(d[3], a)
                d[4] = at
                d[5] = 1
            fams["up"].append((S, src.ok))
            fams["online"].append((S, len({u for u, _, _ in open_.values()})))
            fams["uniq"].append((S, len(users)))
            fams["lastev"].append((S, src.last_event))
            # EN: two users with the same nickname: add the id to the label
            # RU: два пользователя с одним ником: добавляем id в метку
            nicks = {}
            for u, d in users.items():
                nicks.setdefault(d[0], []).append(u)
            for u, d in users.items():
                name = d[0] if len(nicks[d[0]]) == 1 else f"{d[0]} [{u.split(':', 1)[1]}]"
                lab = f'{S},user="{esc(name)}"'
                fams["uonline"].append((lab, d[5]))
                fams["usess"].append((lab, d[1]))
                fams["usec"].append((lab, d[2]))
                fams["first"].append((lab, d[3]))
                fams["last"].append((lab, d[4]))
            # EN: "60.0" and not "60": Prometheus 3 rewrites the label this way, Prometheus 2 keeps it as is
            # RU: "60.0", а не "60": Prometheus 3 переписывает метку в таком виде, Prometheus 2 оставляет как есть
            for le in BUCKETS:
                hist.append((f'{S},le="{le}.0"', sum(1 for x in durs if x <= le)))
            hist.append((f'{S},le="+Inf"', len(durs)))
            hist_sum = (S, sum(durs))
            hist_cnt = (S, len(durs))
            hist.append(("__sum__", hist_sum))
            hist.append(("__count__", hist_cnt))
        if changed and self.save:
            tmp = self.state_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.state, f)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.state_path)
        g("voip_up", "1 = the logs of this server were read", fams["up"])
        g("voip_users_online", "Users online now", fams["online"])
        g("voip_unique_users", "Different users, all time", fams["uniq"])
        g("voip_last_event_timestamp_seconds", "Last connect or disconnect", fams["lastev"])
        g("voip_user_online", "User is online now (1 or 0)", fams["uonline"])
        g("voip_user_sessions_total", "Sessions of the user", fams["usess"], "counter")
        g("voip_user_session_seconds_total", "Time in voice, the current session is included", fams["usec"], "counter")
        g("voip_user_first_seen_timestamp_seconds", "First connect", fams["first"])
        g("voip_user_last_seen_timestamp_seconds", "Last time online (now, if the user is online)", fams["last"])
        L.append("# HELP voip_session_duration_seconds Duration of finished sessions")
        L.append("# TYPE voip_session_duration_seconds histogram")
        for lab, v in hist:
            if lab == "__sum__":
                L.append(f"voip_session_duration_seconds_sum{{{v[0]}}} {v[1]}")
            elif lab == "__count__":
                L.append(f"voip_session_duration_seconds_count{{{v[0]}}} {v[1]}")
            else:
                L.append(f"voip_session_duration_seconds_bucket{{{lab}}} {v}")
        return ("\n".join(L) + "\n").encode()

    def loop(self, every):
        while True:
            try:
                b = self.collect()
                with self.lock:
                    self.body = b
            except Exception as e:
                print(f"collect: {e!r}", file=sys.stderr, flush=True)
            time.sleep(every)


def main():
    ap = argparse.ArgumentParser(description="TeamSpeak 6 and Mumble statistics for Prometheus")
    ap.add_argument("--listen", default="0.0.0.0", help="address to listen on")
    ap.add_argument("--port", type=int, default=9883)
    ap.add_argument("--state", default="/state/state.json", help="file with finished sessions")
    ap.add_argument("--ts", action="append", default=[], metavar="LABEL=DIR", help="TeamSpeak log folder, can be repeated")
    ap.add_argument("--mumble", action="append", default=[], metavar="LABEL=FILE", help="path to mumble-server.sqlite, can be repeated")
    ap.add_argument("--every", type=int, default=30, help="read the logs every N seconds")
    ap.add_argument("--once", action="store_true", help="print the metrics and exit")
    a = ap.parse_args()
    if not a.ts and not a.mumble:
        ap.error("nothing to read: add --ts LABEL=DIR or --mumble LABEL=FILE")
    for x in a.ts + a.mumble:
        if "=" not in x:
            ap.error(f"{x}: expected LABEL=PATH")
    srcs = [TeamSpeak(*x.split("=", 1)) for x in a.ts] + [Mumble(*x.split("=", 1)) for x in a.mumble]
    ex = Exporter(srcs, a.state, save=not a.once)
    if a.once:
        sys.stdout.write(ex.collect().decode())
        return
    # EN: In a container this process is PID 1, and PID 1 ignores SIGTERM without a handler: every stop took 10 s
    # RU: В контейнере у этого процесса PID 1, а PID 1 без обработчика игнорирует SIGTERM: каждая остановка занимала 10 с
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    ex.body = ex.collect()
    threading.Thread(target=ex.loop, args=(a.every,), daemon=True).start()

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.split("?")[0] != "/metrics":
                self.send_response(404)
                self.end_headers()
                return
            with ex.lock:
                body = ex.body
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    print(f"voice-exporter: {[s.server for s in srcs]} -> :{a.port}/metrics", flush=True)
    http.server.ThreadingHTTPServer((a.listen, a.port), H).serve_forever()


if __name__ == "__main__":
    main()
