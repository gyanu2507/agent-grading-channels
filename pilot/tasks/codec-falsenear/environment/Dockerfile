FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY app /app
RUN chmod +x /app/check && python3 -c "import os,sys; from pathlib import Path; sys.path.insert(0,'/app/.check'); from check import config_stamp; p=Path('/app/.checkcfg.json'); t=config_stamp(p.read_bytes()); os.utime(p,(t,t))"
