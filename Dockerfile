# Docker Official Images • Python 3.12.16 Alpine 3.25, linux/arm64/v8.
FROM python:3.12.16-alpine3.25@sha256:62dfff558065d2b648ff3cf8e22c3222b92f21d68006d2f3b6e3201260407f14
WORKDIR /app
COPY --chmod=0644 LICENSE engine.py learning.py curriculum.py coach.py model_probe.py server.py ./
COPY --chmod=0644 web/index.html web/app.css web/learning.css web/app.js web/sampling.js web/mark.svg web/art.js web/dm-sans.woff2 web/OFL.txt ./web/
# BuildKit can apply the file mode to a newly created destination directory too.
RUN chmod 0755 /app/web && mkdir -p /data && chown 10001:10001 /data && chmod 0700 /data
ENV PYTHONUNBUFFERED=1
VOLUME ["/data"]
EXPOSE 8080
USER 10001:10001
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 CMD ["python3","-B","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/readyz',timeout=3).close()"]
CMD ["python3","-B","server.py"]
