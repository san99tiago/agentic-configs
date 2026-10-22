# Root Makefile: run every target from the repository root.
# Select the environment with DEPLOYMENT_ENVIRONMENT (default: dev), e.g. DEPLOYMENT_ENVIRONMENT=prod make diff
.PHONY: install test synth diff deploy destroy clean

install:
	cd infrastructure && poetry install

test:
	cd infrastructure && poetry run pytest -v

synth:
	cd infrastructure && cdk synth

diff:
	cd infrastructure && cdk diff

deploy:
	cd infrastructure && cdk deploy --all

destroy:
	cd infrastructure && cdk destroy --all

clean:
	rm -rf infrastructure/.venv infrastructure/cdk.out
