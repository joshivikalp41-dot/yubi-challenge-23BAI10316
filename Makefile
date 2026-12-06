PYTHON ?= python
IMAGE ?= voice-agent-audit

.PHONY: test benchmark run docker-build docker-run

test:
	$(PYTHON) -m pytest -q

benchmark:
	$(PYTHON) -m src.main

run: test
	$(PYTHON) -m src.main

docker-build:
	docker build -t $(IMAGE) .

docker-run: docker-build
	docker run --rm $(IMAGE)