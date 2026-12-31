# Two separate systems from one codebase. See README.md.
PY     = .venv/bin/python
FIRM   = BRIANSLAW_SIDE=firm BRIANSLAW_DEMO=1 $(PY) app/manage.py
NET    = BRIANSLAW_SIDE=network BRIANSLAW_DEMO=1 $(PY) app/manage.py

setup: bridge
	python3 -m venv .venv
	.venv/bin/pip install -q -r app/requirements.txt

bridge:
	git submodule update --init
	$(MAKE) -C nomgr_bridge

demo:
	$(FIRM) migrate -v 0
	$(FIRM) demo
	$(NET) migrate -v 0
	$(NET) demo

run-firm:
	$(FIRM) runserver 8001

run-network:
	$(NET) runserver 8002

test:
	cd app && BRIANSLAW_SIDE=firm BRIANSLAW_DEMO=1 ../$(PY) manage.py test firm pay
	cd app && BRIANSLAW_SIDE=network BRIANSLAW_DEMO=1 ../$(PY) manage.py test network pay
	$(FIRM) makemigrations --check --dry-run
	$(NET) makemigrations --check --dry-run
	node --test tests/rules.test.js

.PHONY: setup bridge demo run-firm run-network test
