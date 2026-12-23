FROM python:3.13-slim
COPY pyproject.toml README.md LICENSE /src/
COPY src /src/src
# The pinned file is downloaded and converted once, at build time, after its hash is checked.
RUN pip install --no-cache-dir /src && rm -rf /src \
    && useradd --system --uid 10001 souq && mkdir /data \
    && souq --data /data fetch && chown -R 10001 /data
USER 10001
ENTRYPOINT ["souq", "--data", "/data"]
CMD ["top"]
