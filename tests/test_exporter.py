#!/usr/bin/env python3
"""EN: Run: python3 -m unittest discover -s tests
RU: Запуск: python3 -m unittest discover -s tests
"""
import importlib.util
import os
import pathlib
import sqlite3
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("voice_exporter", ROOT / "voice-exporter.py")
vx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vx)


def ts_line(at, what, nick, uid, tail=""):
    return f"2026-01-01 {at}.123456|INFO    |VirtualServer |1  |client {what} '{nick}'(id:{uid}) {tail}\n"


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.addCleanup(self.tmp.cleanup)

    def log(self, start, text):
        with open(f"{self.dir}/tsserver_2026-01-01__{start}.000000_1.log", "w", encoding="utf-8") as f:
            f.write(text)

    def metrics(self, *sources, exporter=None):
        text = (exporter or vx.Exporter(list(sources), self.dir + "/state.json")).collect().decode()
        return dict(line.rsplit(" ", 1) for line in text.splitlines() if not line.startswith("#"))

    def test_teamspeak_sessions(self):
        self.log("10_00_00", ts_line("10:00:00", "connected", "Alice", 2, "from 203.0.113.7:50000")
                 + ts_line("10:10:00", "disconnected", "Alice", 2, "reason 'reasonmsg=bye'")
                 + ts_line("11:00:00", "connected", "Alice's \"cat\" \\o/", 3))
        m = self.metrics(vx.TeamSpeak("ts", self.dir))
        self.assertEqual(m['voip_up{server="ts"}'], "1")
        self.assertEqual(m['voip_users_online{server="ts"}'], "1")
        self.assertEqual(m['voip_user_session_seconds_total{server="ts",user="Alice"}'], "600")
        self.assertEqual(m['voip_user_online{server="ts",user="Alice\'s \\"cat\\" \\\\o/"}'], "1")
        self.assertEqual(m['voip_session_duration_seconds_bucket{server="ts",le="900.0"}'], "1")

    def test_restart_closes_old_sessions(self):
        self.log("10_00_00", ts_line("10:00:00", "connected", "Bob", 2) + ts_line("10:05:00", "connected", "Carol", 3))
        self.log("12_00_00", ts_line("12:00:00", "connected", "Carol", 3))
        m = self.metrics(vx.TeamSpeak("ts", self.dir))
        self.assertEqual(m['voip_user_online{server="ts",user="Bob"}'], "0")
        self.assertEqual(m['voip_user_session_seconds_total{server="ts",user="Bob"}'], "300")
        self.assertEqual(m['voip_user_sessions_total{server="ts",user="Carol"}'], "2")

    def test_history_stays_when_logs_are_deleted(self):
        self.log("10_00_00", ts_line("10:00:00", "connected", "Dave", 2) + ts_line("10:01:00", "disconnected", "Dave", 2))
        self.metrics(vx.TeamSpeak("ts", self.dir))
        for name in os.listdir(self.dir):
            if name.endswith(".log"):
                os.remove(f"{self.dir}/{name}")
        self.assertEqual(self.metrics(vx.TeamSpeak("ts", self.dir))['voip_user_sessions_total{server="ts",user="Dave"}'], "1")

    def test_same_nickname_gets_the_id(self):
        self.log("10_00_00", "".join(ts_line("10:00:00", "connected", "Eve", uid) for uid in (2, 3)))
        m = self.metrics(vx.TeamSpeak("ts", self.dir))
        self.assertIn('voip_user_online{server="ts",user="Eve [2]"}', m)
        self.assertIn('voip_user_online{server="ts",user="Eve [3]"}', m)

    def test_mumble(self):
        db = self.dir + "/mumble-server.sqlite"
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE slog(server_id INTEGER NOT NULL, msg TEXT, msgtime DATE)")
        con.executemany("INSERT INTO slog VALUES (1, ?, ?)", [
            ("<1:(-1)> New connection: 203.0.113.9:40000", "2026-01-01 10:00:00"),
            ("<1:(-1)> Connection closed: The remote host closed the connection [1]", "2026-01-01 10:00:01"),
            ("<2:Frank(5)> Authenticated", "2026-01-01 11:00:00"),
            ("<2:Frank(5)> Connection closed: The remote host closed the connection [1]", "2026-01-01 11:30:00"),
            ("<3:Guest(-1)> Authenticated", "2026-01-01 12:00:00")])
        con.commit()
        con.close()
        m = self.metrics(vx.Mumble("mb", db))
        self.assertEqual(m['voip_unique_users{server="mb"}'], "2")
        self.assertEqual(m['voip_user_session_seconds_total{server="mb",user="Frank"}'], "1800")
        self.assertEqual(m['voip_users_online{server="mb"}'], "1")

    def test_goodbye_message_is_not_an_event(self):
        self.log("10_00_00", ts_line("10:00:00", "connected", "Alice", 2, "from 203.0.113.7:50000")
                 + ts_line("10:00:00", "connected", "Bob", 3, "using a myTeamSpeak ID (abc=) from 203.0.113.8:50000")
                 + ts_line("10:10:00", "disconnected", "Alice", 2, "reason 'reasonmsg=secret bye'(id:3) reason '"))
        m = self.metrics(vx.TeamSpeak("ts", self.dir))
        self.assertEqual(m['voip_user_online{server="ts",user="Alice"}'], "0")
        self.assertEqual(m['voip_user_online{server="ts",user="Bob"}'], "1")
        self.assertFalse([k for k in m if "secret" in k])

    def test_same_second_and_second_connection(self):
        self.log("10_00_00", ts_line("10:00:00", "connected", "Alice", 2) + ts_line("10:00:00", "disconnected", "Alice", 2)
                 + ts_line("11:00:00", "connected", "Bob", 3) + ts_line("11:10:00", "connected", "Bob", 3)
                 + ts_line("11:20:00", "disconnected", "Bob", 3))
        m = self.metrics(vx.TeamSpeak("ts", self.dir))
        self.assertEqual(m['voip_user_online{server="ts",user="Alice"}'], "0")
        self.assertEqual(m['voip_user_online{server="ts",user="Bob"}'], "1")

    def test_counters_never_go_back(self):
        self.log("10_00_00", ts_line("10:00:00", "connected", "Carol", 2))
        exporter = vx.Exporter([vx.TeamSpeak("ts", self.dir)], self.dir + "/state.json")
        key = 'voip_user_session_seconds_total{server="ts",user="Carol"}'
        before = int(self.metrics(exporter=exporter)[key])
        # EN: the logs are not readable for a moment
        # RU: журналы на время недоступны для чтения
        os.rename(self.dir, self.dir + ".gone")
        broken = self.metrics(exporter=exporter)
        os.rename(self.dir + ".gone", self.dir)
        self.assertEqual(broken['voip_up{server="ts"}'], "0")
        self.assertGreaterEqual(int(broken[key]), before)
        # EN: restart without "disconnected"
        # RU: перезапуск без "disconnected"
        self.log("12_00_00", ts_line("12:00:00", "connected", "Dave", 3))
        after = self.metrics(exporter=exporter)
        self.assertGreaterEqual(int(after[key]), before)
        self.assertEqual(after['voip_user_online{server="ts",user="Carol"}'], "0")

    def test_damaged_state_is_kept(self):
        with open(self.dir + "/state.json", "w") as f:
            f.write('{"ts": {"sess')
        self.log("10_00_00", ts_line("10:00:00", "connected", "Dave", 2) + ts_line("10:01:00", "disconnected", "Dave", 2))
        self.metrics(vx.TeamSpeak("ts", self.dir))
        self.assertTrue(os.path.exists(self.dir + "/state.json.damaged"))

    def test_empty_folder_is_not_ok(self):
        self.assertEqual(self.metrics(vx.TeamSpeak("ts", self.dir))['voip_up{server="ts"}'], "0")

    def test_no_logs(self):
        m = self.metrics(vx.TeamSpeak("ts", self.dir + "/nothing"), vx.Mumble("mb", self.dir + "/nothing.sqlite"))
        self.assertEqual((m['voip_up{server="ts"}'], m['voip_up{server="mb"}']), ("0", "0"))

    def test_stops_on_sigterm(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.Popen([sys.executable, "-u", str(ROOT / "voice-exporter.py"), "--ts", "ts=" + tmp, "--state", tmp + "/state.json",
                                  "--listen", "127.0.0.1", "--port", "0"], stdout=subprocess.PIPE, text=True)
            self.addCleanup(p.kill)
            self.assertIn("/metrics", p.stdout.readline())     # started · запустился
            p.terminate()
            self.assertEqual(p.wait(timeout=5), 0)
            p.stdout.close()


if __name__ == "__main__":
    unittest.main()
