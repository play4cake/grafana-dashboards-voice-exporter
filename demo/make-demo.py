#!/usr/bin/env python3
"""EN: Invents a week of two TeamSpeak servers and a Mumble server: logs for the exporter and history for Prometheus.

   All nicknames and addresses are made up. Usage: make-demo.py OUTPUT_DIR
RU: Придумывает неделю двух серверов TeamSpeak и сервера Mumble: журналы для экспортёра и историю для Prometheus.

   Все ники и адреса придуманы. Запуск: make-demo.py ПАПКА
"""
import importlib.util
import pathlib
import random
import sqlite3
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1])
STEP, DAYS = 120, 7
CREW = {"teamspeak-main": ["Alice", "Bob", "Carol", "Dave", "Erin", "Frank", "Grace"],
        "teamspeak-games": ["Heidi", "Ivan", "Judy", "Mallory", "Niaj"],
        "mumble": ["Olivia", "Peggy", "Rupert", "Sybil"]}

spec = importlib.util.spec_from_file_location("voice_exporter", ROOT / "voice-exporter.py")
vx = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True
spec.loader.exec_module(vx)

rnd = random.Random(6)
now = int(time.time())
begin = now - DAYS * 86400


def events_of(users):
    """EN: Evening people: 0-2 sessions a day, some of them are in voice right now.
    RU: Вечерние люди: 0-2 сессии в день, некоторые сейчас в голосе.
    """
    out = []
    for uid, nick in enumerate(users, 2):
        love = rnd.uniform(0.35, 0.95)
        free = begin
        for day in range(DAYS + 1):
            for _ in range(2):
                start = begin + day * 86400 + int(rnd.gauss(0, 2.2 * 3600))
                length = int(min(7 * 3600, max(40, rnd.lognormvariate(8.3, 1.1))))
                if rnd.random() < love and start > free and start + length < now - 1800:
                    out += [(start, "start", uid, nick), (start + length, "end", uid, nick)]
                    free = start + length + 600
        if uid % 3 == 0:
            out.append((now - rnd.randint(600, 7000), "start", uid, nick))
    return sorted(out)


def stamp(t):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(t))


class Replay(vx.Source):
    """EN: The same session logic as in the exporter, but only with events before the moment we replay.
    RU: Та же логика сессий, что в экспортёре, но только с событиями до момента, который воспроизводится.
    """

    def __init__(self, server, events):
        super().__init__(server)
        prefix = "mb:" if server == "mumble" else "ts:"
        self.events = [(t, kind, str(uid), f"{prefix}{uid}", nick) for t, kind, uid, nick in events]

    def read(self):
        return self.sessions_from([[e for e in self.events if e[0] <= time.time()]])


sources = []
for server, crew in CREW.items():
    events = events_of(crew)
    sources.append(Replay(server, events))
    folder = OUT / server
    folder.mkdir(parents=True, exist_ok=True)
    if server == "mumble":
        db = folder / "mumble-server.sqlite"
        db.unlink(missing_ok=True)
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE slog(server_id INTEGER NOT NULL, msg TEXT, msgtime DATE)")
        con.executemany("INSERT INTO slog VALUES (1, ?, ?)", [
            (f"<{uid}:{nick}({uid})> " + ("Authenticated" if kind == "start" else "Connection closed: The remote host closed the connection [1]"),
             stamp(t)) for t, kind, uid, nick in events])
        con.commit()
        con.close()
    else:
        for old in folder.glob("tsserver_*.log"):
            old.unlink()
        name = time.strftime("tsserver_%Y-%m-%d__%H_%M_%S.000000_1.log", time.gmtime(begin))
        with open(folder / name, "w", encoding="utf-8") as f:
            for t, kind, uid, nick in events:
                tail = "from 203.0.113.7:50000" if kind == "start" else "reason 'reasonmsg=leaving'"
                f.write(f"{stamp(t)}.000000|INFO    |VirtualServer |1  |client {kind.replace('start', 'connected').replace('end', 'disconnected')} "
                        f"'{nick}'(id:{uid}) {tail}\n")

# EN: history: ask the exporter what it would show at every step
# RU: история: спрашиваем у экспортёра, что он показал бы на каждом шаге
real_time = time.time
history = {}
with tempfile.TemporaryDirectory() as tmp:
    exporter = vx.Exporter(sources, tmp + "/state.json")
    for moment in range(begin, now, STEP):
        time.time = lambda: moment
        for line in exporter.collect().decode().splitlines():
            if not line.startswith("#"):
                series, value = line.rsplit(" ", 1)
                history.setdefault(series.split("{")[0], []).append((series, value, moment))
time.time = real_time
with open(OUT / "history.om", "w", encoding="utf-8") as f:
    for rows in history.values():
        for series, value, moment in rows:
            f.write(series.replace("{", '{instance="exporter:9883",job="voice-exporter",', 1) + f" {value} {moment}\n")
    f.write("# EOF\n")
print(f"demo data: {DAYS} days, {sum(len(r) for r in history.values())} samples")
