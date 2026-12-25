FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends clang python3 libc6-dev && rm -rf /var/lib/apt/lists/*
WORKDIR /work
ENV PATH="/tools:/tools/compiler:${PATH}" LANG=C.UTF-8
