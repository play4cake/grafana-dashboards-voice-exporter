FROM docker.io/library/python:3.15-alpine
COPY --chmod=0755 voice-exporter.py /usr/local/bin/voice-exporter.py
# EN: any user can keep the state, so the container also works without root
# RU: состояние может хранить любой пользователь, поэтому контейнер работает и без root
RUN mkdir -m 1777 /state
LABEL org.opencontainers.image.title="voice-exporter" \
      org.opencontainers.image.description="TeamSpeak 6 and Mumble statistics for Prometheus" \
      org.opencontainers.image.source="https://github.com/play4cake/grafana-dashboards-voice-exporter" \
      org.opencontainers.image.licenses="MIT"
VOLUME /state
EXPOSE 9883/tcp
ENTRYPOINT ["python3", "-u", "/usr/local/bin/voice-exporter.py"]
