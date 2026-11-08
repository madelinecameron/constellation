FROM python:3.12-slim
RUN useradd -r -s /bin/false appuser
WORKDIR /app

# Install the clawband-connector SDK from a build context (additional_contexts:
# sdk: ../../connector-python). Vendoring at build time avoids requiring
# GitHub credentials inside the builder.
COPY --from=sdk . /tmp/sdk
RUN pip install --no-cache-dir /tmp/sdk

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
USER appuser
EXPOSE 50051
CMD ["python", "main.py"]
