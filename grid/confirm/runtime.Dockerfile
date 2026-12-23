FROM node:22-trixie-slim AS provider
RUN npm install -g @openai/codex@0.179.0 && codex --version
FROM python:3.12-slim
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt && rm /tmp/requirements.txt
COPY --from=provider /usr/local/bin/node /usr/local/bin/node
COPY --from=provider /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/@openai/codex/bin/codex.js /usr/local/bin/codex && codex --version
WORKDIR /app
