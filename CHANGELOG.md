# Changelog

## Unreleased

## 1.0.1 — 2026-12-31

- The exporter stops at once on SIGTERM. Before, the container was killed after the stop timeout (about 10 seconds).
- Base image Python 3.15.
- `SECURITY.md`: how to report a vulnerability. Dependabot keeps the GitHub Actions and the base image up to date.
- README: pictures, how to run with `docker run`, `podman run` and `podman compose`, the same content in English and Russian.
- Comments in the code are in English and Russian.

## 1.0.0 — 2026-12-16

First release.

- An exporter for TeamSpeak 6 and Mumble: it only reads the logs, no query password needed.
- A Grafana dashboard in English and Russian: who is online, the timeline, time and sessions of every user.
- Files for Docker and Podman, alert rules and a demo with invented data.
