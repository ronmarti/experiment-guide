FROM python:3.12-slim AS prod-cpu-base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    VIRTUAL_ENV=/opt/experiment-guide-venv \
    PYTHONPATH=/app \
    MPLBACKEND=Agg

ENV PATH="$VIRTUAL_ENV/bin:$PATH"
WORKDIR /app

RUN python -m venv "$VIRTUAL_ENV"
# Install Poetry outside the application environment so it is not copied into production.
RUN /usr/local/bin/python -m pip install --no-cache-dir poetry==2.1.3
COPY pyproject.tom[l] poetry.loc[k] ./
# Install the locked dependencies, then replace CUDA Torch and remove its GPU-only dependencies.
RUN poetry install --only main --no-interaction --no-ansi --no-cache --no-root \
    && python -m pip install --no-cache-dir --force-reinstall --no-deps \
        --index-url https://download.pytorch.org/whl/cpu \
        "torch==$(python -c "from importlib.metadata import version; print(version('torch').split('+')[0])")+cpu" \
    && python -c 'import importlib.metadata as m, subprocess, sys; names = sorted(d.metadata["Name"] for d in m.distributions() if d.metadata["Name"].lower().startswith(("nvidia-", "cuda-")) or d.metadata["Name"].lower() == "triton"); print("Removing GPU packages:", ", ".join(names), flush=True); subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", *names], check=True) if names else None' \
    && python -m pip check \
    && python -c "import torch; assert torch.version.cuda is None, 'CPU image must not load CUDA PyTorch'"

FROM python:3.12-slim AS prod-cpu

ENV VIRTUAL_ENV=/opt/experiment-guide-venv \
    PYTHONPATH=/app \
    PYTHONUNBUFFERED=1 \
    MPLBACKEND=Agg \
    OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1
ENV PATH="$VIRTUAL_ENV/bin:$PATH"
WORKDIR /app

COPY --from=prod-cpu-base /opt/experiment-guide-venv /opt/experiment-guide-venv
COPY . ./
EXPOSE 8765
HEALTHCHECK NONE
# A single worker keeps one shared training job visible to every browser session.
CMD ["sh", "-c", "solara run gui/app.py --host 0.0.0.0 --port ${PORT:-8765} --production --workers 1 --no-open"]