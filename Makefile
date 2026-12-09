.PHONY: all discover prove-artifactory validate test report wave-plan clean

all: discover prove-artifactory validate test report

discover:
	python3 tools/discover.py

prove-artifactory:
	python3 tools/prove_artifactory.py

validate:
	python3 tools/validate.py

test:
	python3 -m unittest discover -s tests -v

report:
	python3 tools/build_report.py

wave-plan:
	python3 .devin/skills/migrate-estate/workflow.py

clean:
	rm -rf .artifactory-cache .staging __pycache__ tools/__pycache__ tests/__pycache__
