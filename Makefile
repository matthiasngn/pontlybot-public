PYTHON ?= python3

.PHONY: all test example sizing draws

all: test sizing draws

test:
	$(PYTHON) -m pytest -q

example:
	$(PYTHON) -m examples.match

sizing:
	$(PYTHON) -m experiments.sizing

draws:
	$(PYTHON) -m experiments.draws
