export PATH := $(CURDIR)/.tools/compiler:$(CURDIR)/.tools:$(PATH)
BLOOD ?= $(if $(wildcard .tools/compiler/blood),./.tools/compiler/blood,blood)
PYTHON ?= python3
PREFIX ?= $(HOME)/.local

.PHONY: all install test bench linux-bench
all: gill

install:
	@sh scripts/install.sh "$(PREFIX)" "$(BLOOD)"

gill: $(wildcard *.blood)
	"$(BLOOD)" build -o $@

test: gill
	"$(BLOOD)" check
	"$(BLOOD)" lint
	"$(BLOOD)" test
	$(PYTHON) bench/test_cli.py -v

bench: gill
	$(PYTHON) bench/run.py

linux-bench:
	docker build --platform linux/arm64 -t gill-bench:local - < bench/Dockerfile
	docker run --rm --network=none --platform linux/arm64 \
		-v "$(CURDIR)/.tools/linux:/tools:ro" -v "$(CURDIR):/src:ro" \
		gill-bench:local sh -ec 'cp /src/*.blood .; cp -r /src/bench .; blood build -o gill; python3 bench/run.py'

.PHONY: compare linux-compare
compare: gill
	@$(PYTHON) bench/compare.py

linux-compare:
	@docker run --rm --network=none --platform linux/arm64 \
		-v "$(CURDIR)/.tools/linux:/tools:ro" -v "$(CURDIR):/src:ro" \
		gill-bench:local sh -ec 'cp /src/*.blood .; cp -r /src/bench .; blood build -o gill >&2; python3 bench/compare.py'

.PHONY: properties
properties:
	"$(BLOOD)" test --engine vm --tag property --seeds 256

.PHONY: charts
charts:
	$(PYTHON) bench/charts.py
