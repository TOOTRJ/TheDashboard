# Local synthetic profiling image. No service, credentials or runtime sources.
FROM docker.io/library/python@sha256:eb5be8e5b4d0a159c237946bbdd06356dda5d19c30fc4f7843e8046d3a590333
ENV PYTHON_DOTENV_DISABLED=1 VN_DOTENV_DISABLED=1 PYTHONDONTWRITEBYTECODE=1 VN_SERVICE_MODE=closed
WORKDIR /opt/dashboard-profile
COPY requirements.txt ./
RUN python -I -B -m pip --isolated --disable-pip-version-check install --no-cache-dir --only-binary=:all: --require-hashes -r requirements.txt && python -I -B -m pip --isolated --disable-pip-version-check check
USER 10001:10001
ENTRYPOINT ["/usr/local/bin/python", "-I", "-B"]
