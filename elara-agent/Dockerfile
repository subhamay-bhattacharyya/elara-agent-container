# Elara — ShopSmart AI Customer Support Agent
# Module 03: Runtime — the Module 02 agent with an AgentCore entrypoint.
# Tools are still simulated; no Knowledge Base yet.
# Multi-stage build for a lean production image.

# ── Stage 1: dependency builder ───────────────────────────────────────────────
FROM python:3.11-slim AS builder

WORKDIR /build

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# ── Stage 2: runtime image ────────────────────────────────────────────────────
FROM python:3.11-slim AS runtime

RUN useradd --create-home --shell /bin/bash elara
WORKDIR /app

COPY --from=builder /install /usr/local

# Copy agent source — Module 03 has agent.py and config.py only
COPY --chown=elara:elara agent.py .
COPY --chown=elara:elara config.py .

USER elara

EXPOSE 8080

CMD ["python", "agent.py"]