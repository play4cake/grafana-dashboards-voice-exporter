#!/usr/bin/env python3
"""EN: Builds dashboards/voice-exporter-{en,ru}.json. Edit this file, not the JSON.

     python3 tools/make-dashboards.py           write the files
     python3 tools/make-dashboards.py --check   only compare, for CI
RU: Собирает dashboards/voice-exporter-{en,ru}.json. Правьте этот файл, а не JSON.

     python3 tools/make-dashboards.py           записать файлы
     python3 tools/make-dashboards.py --check   только сравнить, для CI
"""
import itertools
import json
import pathlib
import sys

OUT = pathlib.Path(__file__).resolve().parent.parent / "dashboards"
DS = {"type": "prometheus", "uid": "${datasource}"}
GREEN, RED, ORANGE, BLUE, PURPLE, YELLOW, GREY = "#56A64B", "#E02F44", "#FF9830", "#3274D9", "#A352CC", "#F2CC0C", "#3a3a3a"
S = '{server=~"$server"}'


def build(lang):
    ids = itertools.count(1)
    panels = []

    def t(en, ru):
        return ru if lang == "ru" else en

    def tgt(expr, legend="", ref="A", instant=False, fmt=None):
        q = {"datasource": DS, "expr": expr, "legendFormat": legend, "refId": ref, "range": not instant, "instant": instant}
        if fmt:
            q["format"] = fmt
        return q

    def panel(typ, title, targets, x, y, w, h, defaults=None, options=None, overrides=None, desc="", transformations=None):
        p = {"id": next(ids), "type": typ, "title": title, "description": desc, "datasource": DS,
             "gridPos": {"h": h, "w": w, "x": x, "y": y}, "targets": targets,
             "fieldConfig": {"defaults": defaults or {}, "overrides": overrides or []}, "options": options or {}}
        if transformations:
            p["transformations"] = transformations
        panels.append(p)

    def row(title, y):
        panels.append({"id": next(ids), "type": "row", "title": title, "collapsed": False, "panels": [],
                       "gridPos": {"h": 1, "w": 24, "x": 0, "y": y}})

    def stat(title, expr, x, y, w, unit="none", color=BLUE, decimals=None, desc="", mappings=None, steps=None,
             no_value="0", legend="", h=4):
        d = {"unit": unit, "color": {"mode": "thresholds"}, "noValue": no_value,
             "thresholds": {"mode": "absolute", "steps": steps or [{"color": color, "value": None}]}}
        if decimals is not None:
            d["decimals"] = decimals
        if mappings:
            d["mappings"] = mappings
        panel("stat", title, [tgt(expr, legend, instant=True)], x, y, w, h, d,
              {"colorMode": "background", "graphMode": "none", "justifyMode": "center",
               "textMode": "value_and_name" if legend else "value", "wideLayout": True, "showPercentChange": False,
               "orientation": "vertical" if legend else "auto",
               "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False}}, desc=desc)

    def bars(title, expr, x, y, w, h, unit, color, legend="{{user}}", desc="", fmt=None, overrides=None):
        panel("bargauge", title, [tgt(expr, legend, instant=True, fmt=fmt)], x, y, w, h,
              {"unit": unit, "min": 0, "decimals": 0, "color": {"mode": "fixed", "fixedColor": color},
               "noValue": t("empty", "пока пусто")},
              {"orientation": "horizontal", "displayMode": "gradient", "valueMode": "color", "namePlacement": "left",
               "showUnfilled": True, "sizing": "auto", "minVizHeight": 16, "maxVizHeight": 26, "text": {"valueSize": 18},
               "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False}}, overrides, desc)

    online_steps = [{"color": GREY, "value": None}, {"color": GREEN, "value": 1}]
    source_map = [{"type": "value", "options": {"0": {"text": t("NO LOGS", "НЕТ ЛОГОВ"), "color": RED, "index": 0},
                                                "1": {"text": "OK", "color": GREEN, "index": 1}}}]
    source_steps = [{"color": RED, "value": None}, {"color": GREEN, "value": 1}]
    no_data = t("no data", "нет данных")

    # ---- all servers · все серверы
    y = 0
    row(t("All servers", "Все серверы"), y)
    y += 1
    stat(t("Online now", "Онлайн сейчас"), "voip_users_online", 0, y, 8, steps=online_steps, legend="{{server}}", no_value=no_data, h=7)
    panel("timeseries", t("Online", "Онлайн"), [tgt("voip_users_online", "{{server}}")], 8, y, 16, 7,
          {"unit": "none", "min": 0, "decimals": 0, "color": {"mode": "palette-classic"},
           "custom": {"drawStyle": "line", "lineInterpolation": "stepAfter", "lineWidth": 2, "fillOpacity": 10,
                      "showPoints": "never", "spanNulls": True}},
          {"legend": {"showLegend": True, "displayMode": "table", "placement": "right", "calcs": ["max"]},
           "tooltip": {"mode": "multi", "sort": "desc"}})
    y += 7

    # ---- one server · один сервер
    row("$server", y)
    y += 1
    stat(t("Online now", "Онлайн сейчас"), f"voip_users_online{S}", 0, y, 3, steps=online_steps)
    stat(t("Users", "Людей"), f"voip_unique_users{S}", 3, y, 3,
         desc=t("Different users, all time", "Разных пользователей за всё время"))
    stat(t("Sessions", "Сессий"), f"sum(voip_user_sessions_total{S})", 6, y, 3, color=PURPLE,
         desc=t("Finished and current sessions", "Завершённые и идущие сейчас"))
    stat(t("Time in voice", "Времени в голосе"), f"sum(voip_user_session_seconds_total{S})", 9, y, 4, unit="s", color=ORANGE, decimals=1,
         desc=t("All sessions of all users together", "Все сессии всех пользователей вместе"))
    stat(t("Average session", "Средняя сессия"), f"voip_session_duration_seconds_sum{S} / (voip_session_duration_seconds_count{S} > 0)",
         13, y, 4, unit="s", color=YELLOW, decimals=1, no_value=t("no sessions", "нет сессий"),
         desc=t("Finished sessions only", "Только завершённые сессии"))
    stat(t("Last event", "Последнее событие"),
         f"time() - voip_last_event_timestamp_seconds{S} > 0 and voip_last_event_timestamp_seconds{S} > 0", 17, y, 4, unit="s", decimals=0,
         no_value=t("not yet", "ещё не было"), desc=t("Time since the last connect or disconnect", "Сколько прошло с последнего входа или выхода"))
    stat(t("Logs", "Логи"), f"voip_up{S}", 21, y, 3, mappings=source_map, steps=source_steps, no_value=no_data,
         desc=t("OK = the exporter can read the logs of the server", "OK = экспортер читает логи сервера"))
    y += 4
    panel("timeseries", t("Online", "Онлайн"), [tgt(f"voip_users_online{S}", t("online", "онлайн"))], 0, y, 8, 8,
          {"unit": "none", "min": 0, "decimals": 0, "color": {"mode": "fixed", "fixedColor": GREEN},
           "custom": {"drawStyle": "line", "lineInterpolation": "stepAfter", "lineWidth": 2, "fillOpacity": 25,
                      "gradientMode": "opacity", "showPoints": "never", "spanNulls": True}},
          {"legend": {"showLegend": False, "displayMode": "list", "placement": "bottom", "calcs": []},
           "tooltip": {"mode": "single", "sort": "none"}})
    panel("state-timeline", t("Who was in voice", "Кто был в голосе"), [tgt(f"voip_user_online{S} > 0", "{{user}}")], 8, y, 16, 8,
          {"color": {"mode": "fixed", "fixedColor": GREEN}, "noValue": t("nobody", "никого"),
           "mappings": [{"type": "value", "options": {"1": {"text": t("in voice", "в голосе"), "color": GREEN, "index": 0}}}],
           "custom": {"fillOpacity": 80, "lineWidth": 0}},
          {"showValue": "never", "mergeValues": True, "alignValue": "left", "rowHeight": 0.8,
           "legend": {"showLegend": False, "displayMode": "list", "placement": "bottom"},
           "tooltip": {"mode": "single", "sort": "none"}},
          desc=t("A bar = the user was connected. Starts when Prometheus starts to collect the metrics",
                 "Полоса = пользователь был подключён. Начинается с момента, когда Prometheus стал собирать метрики"))
    y += 8
    bars(t("Most time in voice", "Больше всех сидели"), f"sort_desc(voip_user_session_seconds_total{S})", 0, y, 8, 10, "s", ORANGE)
    bars(t("Most sessions", "Чаще всех заходили"), f"sort_desc(voip_user_sessions_total{S})", 8, y, 8, 10, "none", PURPLE)
    buckets = {"60.0": t("up to 1 min", "до 1 мин"), "300.0": t("1–5 min", "1–5 мин"), "900.0": t("5–15 min", "5–15 мин"),
               "1800.0": t("15–30 min", "15–30 мин"), "3600.0": t("30–60 min", "30–60 мин"), "7200.0": t("1–2 h", "1–2 ч"),
               "14400.0": t("2–4 h", "2–4 ч"), "28800.0": t("4–8 h", "4–8 ч"), "+Inf": t("over 8 h", "больше 8 ч")}
    bars(t("How long the sessions are", "Длительность сессий"), f"voip_session_duration_seconds_bucket{S}", 16, y, 8, 10, "none", YELLOW,
         legend="{{le}}", fmt="heatmap", desc=t("Finished sessions by length", "Сколько завершённых сессий какой длины"),
         overrides=[{"matcher": {"id": "byName", "options": k}, "properties": [{"id": "displayName", "value": v}]}
                    for k, v in buckets.items()])
    y += 10

    n = {"user": t("User", "Пользователь"), "Value #A": t("Now", "Сейчас"), "Value #B": t("Sessions", "Сессий"),
         "Value #C": t("Total time", "Всего времени"), "Value #D": t("Average session", "Средняя сессия"),
         "Value #E": t("Last time", "Последний раз"), "Value #F": t("First time", "Впервые")}
    queries = [("A", f"voip_user_online{S}"), ("B", f"voip_user_sessions_total{S}"), ("C", f"voip_user_session_seconds_total{S}"),
               ("D", f"voip_user_session_seconds_total{S} / voip_user_sessions_total{S}"),
               ("E", f"voip_user_last_seen_timestamp_seconds{S} * 1000"), ("F", f"voip_user_first_seen_timestamp_seconds{S} * 1000")]

    def ov(key, *props):
        return {"matcher": {"id": "byName", "options": n[key]}, "properties": [{"id": k, "value": v} for k, v in props]}

    panel("table", t("Users", "Пользователи"), [tgt(f"max by (user) ({e})", "", r, True, "table") for r, e in queries], 0, y, 24, 10,
          {"custom": {"align": "auto", "cellOptions": {"type": "auto"}, "filterable": False}, "noValue": t("nobody yet", "пока никого")},
          {"showHeader": True, "cellHeight": "sm", "footer": {"show": False}, "sortBy": [{"displayName": n["Value #C"], "desc": True}]},
          [ov("Value #A", ("mappings", [{"type": "value", "options": {
              "0": {"text": "—", "color": "#8e8e8e", "index": 0},
              "1": {"text": t("in voice", "в голосе"), "color": GREEN, "index": 1}}}]),
              ("custom.cellOptions", {"type": "color-text"}), ("custom.width", 110)),
           ov("Value #B", ("decimals", 0), ("custom.width", 100)),
           ov("Value #C", ("unit", "s"), ("decimals", 1), ("color", {"mode": "fixed", "fixedColor": ORANGE}),
              ("custom.cellOptions", {"type": "color-text"})),
           ov("Value #D", ("unit", "s"), ("decimals", 1)),
           ov("Value #E", ("unit", "dateTimeFromNow")),
           ov("Value #F", ("unit", "dateTimeAsLocalNoDateIfToday"))],
          transformations=[{"id": "merge", "options": {}},
                           {"id": "organize", "options": {
                               "excludeByName": {"Time": True},
                               "indexByName": {k: i for i, k in enumerate(n)}, "renameByName": n}}])
    y += 10
    panel("timeseries", t("Activity by hour", "Активность по часам"),
          [tgt(f"sum(increase(voip_user_sessions_total{S}[1h]))", t("connects per hour", "подключений за час"), "A"),
           tgt(f"sum(increase(voip_user_session_seconds_total{S}[1h])) / 3600", t("person-hours per hour", "человеко-часов за час"), "B")],
          0, y, 24, 7,
          {"unit": "none", "min": 0, "decimals": 1, "color": {"mode": "palette-classic"},
           "custom": {"drawStyle": "bars", "fillOpacity": 60, "lineWidth": 1, "showPoints": "never", "spanNulls": False}},
          {"legend": {"showLegend": True, "displayMode": "list", "placement": "bottom", "calcs": []},
           "tooltip": {"mode": "multi", "sort": "desc"}})
    for q in panels[-1]["targets"]:
        q["interval"] = "1h"

    return {"uid": f"voice-exporter-{lang}", "title": t("Voice servers", "Голосовые серверы"),
            "description": t("TeamSpeak 6 and Mumble: who is online, sessions, time in voice",
                             "TeamSpeak 6 и Mumble: кто онлайн, сессии, время в голосе")
            + ". https://github.com/play4cake/grafana-dashboards-voice-exporter",
            "tags": ["voice", "teamspeak", "mumble"], "timezone": "browser", "schemaVersion": 41, "editable": True,
            "time": {"from": "now-7d", "to": "now"}, "refresh": "1m", "graphTooltip": 1, "panels": panels,
            "templating": {"list": [
                {"name": "datasource", "label": "Prometheus", "type": "datasource", "query": "prometheus", "hide": 0,
                 "refresh": 1, "current": {}, "options": [], "includeAll": False, "multi": False, "regex": ""},
                {"name": "server", "label": t("Server", "Сервер"), "type": "query", "datasource": DS, "hide": 0,
                 "definition": "label_values(voip_up, server)", "refresh": 2, "sort": 1, "regex": "",
                 "query": {"query": "label_values(voip_up, server)", "refId": "server"},
                 "includeAll": False, "multi": False, "current": {}, "options": []}]}}


bad = 0
for language in ("en", "ru"):
    path = OUT / f"voice-exporter-{language}.json"
    text = json.dumps(build(language), ensure_ascii=False, indent=2) + "\n"
    if "--check" in sys.argv:
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            print(f"{path.name}: old, run tools/make-dashboards.py")
            bad = 1
    else:
        path.write_text(text, encoding="utf-8")
        print(path.name)
sys.exit(bad)
