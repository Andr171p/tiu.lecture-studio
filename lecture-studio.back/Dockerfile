FROM python:3.14-slim

WORKDIR /app

RUN apt-get -o Acquire::Check-Valid-Until=false -o Acquire::Check-Date=false update \
    && apt-get install -y --no-install-recommends \
    ffmpeg \
    fonts-dejavu-core \
    openssh-client \
    rsync \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
RUN python -c "import tomllib, pathlib; deps=tomllib.loads(pathlib.Path('pyproject.toml').read_text(encoding='utf-8'))['project']['dependencies']; pathlib.Path('/tmp/requirements.txt').write_text('\\n'.join(deps)+'\\n', encoding='utf-8')" \
    && pip install --no-cache-dir -r /tmp/requirements.txt

COPY alembic.ini ./
COPY migrations ./migrations
COPY resources ./resources
COPY src ./src

ENV PYTHONPATH=/app/src

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--app-dir", "src"]
