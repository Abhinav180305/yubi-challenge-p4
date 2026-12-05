run:
	docker build --network=host -t voiceaudit .
	docker run --rm voiceaudit

local:
	pip install -r requirements.txt
	PYTHONPATH=src python -m pytest -q
	PYTHONPATH=src python -m voiceaudit.cli
	PYTHONPATH=src python -m voiceaudit.evaluate
