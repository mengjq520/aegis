# Aegis Platform — 维护者快捷命令
.PHONY: sync validate build setup install

sync:
	./bin/aegis sync

validate: sync
	./bin/aegis validate

build:
	./bin/aegis build --force

setup:
	./scripts/maintainer-setup.sh

install:
	./bin/aegis install
