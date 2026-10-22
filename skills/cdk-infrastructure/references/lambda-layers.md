# Lambda Layers Setup

## Overview

When Lambda functions need shared Python dependencies, build them into a Lambda layer from a `lambda-layers/` folder at the repository root (next to `infrastructure/`).

Use layers when:

- functions need external packages (beyond `boto3`, which the runtime already includes);
- several functions share the same dependencies;
- you want small, fast deployment packages for the function code itself.

## Folder structure

```
<repo_root>/
├── Makefile                            # root orchestrator
├── infrastructure/
│   ├── cdk.json                        # app builds the layers first
│   └── cdk/...
└── lambda-layers/
    ├── Makefile                        # delegates to each layer subfolder
    └── common/
        ├── Makefile                    # installs Python deps into modules/python/
        ├── requirements.txt
        └── modules/
            └── README.txt              # placeholder until deps are installed
```

## Root Makefile targets

```makefile
install-layers:
	cd lambda-layers && $(MAKE) install

clean-layers:
	cd lambda-layers && $(MAKE) clean

install: install-layers
	cd infrastructure && poetry install
```

## `lambda-layers/Makefile`

```makefile
install:
	cd common && $(MAKE) install

clean:
	cd common && $(MAKE) clean
```

## `lambda-layers/common/Makefile`

Install wheels that match the Lambda runtime and architecture (ARM64 below; use `manylinux2014_x86_64` for x86_64 functions):

```makefile
install:
	[ -d "modules/python" ] || pip install -r requirements.txt -t modules/python/ \
		--platform manylinux2014_aarch64 --implementation cp --python-version 3.13 --only-binary=:all:

clean:
	rm -rf modules/python
```

- `[ -d "modules/python" ] ||` keeps it idempotent.
- `--platform`, `--implementation`, `--python-version` and `--only-binary=:all:` download Linux wheels that work on Lambda even when you build on macOS or Windows.
- `modules/python/` is the folder layout Lambda expects for Python layers.

## `lambda-layers/common/requirements.txt`

```txt
requests>=2.32.0
aws-lambda-powertools>=3.0.0
```

## `lambda-layers/common/modules/README.txt`

```txt
PLACEHOLDER: the Makefile installs the Python modules of this layer here at build time.
```

## `cdk.json` app command

The CDK CLI runs from `infrastructure/`, so build the layers through the root Makefile first:

```json
{
  "app": "make -C .. install-layers 1>&2 && poetry run python cdk/app.py"
}
```

## Using the layer in a stack

```python
from pathlib import Path
from aws_cdk import aws_lambda

REPO_ROOT = Path(__file__).resolve().parents[3]  # <repo>/infrastructure/cdk/stacks/<file>.py
PATH_TO_COMMON_LAYER = str(REPO_ROOT / "lambda-layers" / "common" / "modules")

self.common_layer = aws_lambda.LayerVersion(
    self,
    "CommonLayer",
    layer_version_name=f"{self.main_resources_name}-common-{self.deployment_environment}",
    code=aws_lambda.Code.from_asset(PATH_TO_COMMON_LAYER),
    compatible_runtimes=[aws_lambda.Runtime.PYTHON_3_13],
    compatible_architectures=[aws_lambda.Architecture.ARM_64],
    description=f"Common dependencies layer for {self.main_resources_name}",
)

self.my_function = aws_lambda.Function(
    self,
    "MyFunction",
    function_name=f"{self.main_resources_name}-processor-{self.deployment_environment}",
    runtime=aws_lambda.Runtime.PYTHON_3_13,
    architecture=aws_lambda.Architecture.ARM_64,
    handler="index.handler",
    code=aws_lambda.Code.from_asset(str(REPO_ROOT / "backend" / "processor")),
    layers=[self.common_layer],
)
```

Keep the layer architecture, the pip `--platform` and the function `architecture` aligned.

## Adding a new layer

1. Create `lambda-layers/<name>/` with `Makefile`, `requirements.txt` and `modules/README.txt`.
2. Add it to `lambda-layers/Makefile` (`install` and `clean`).
3. Reference it in the stack with its own `LayerVersion`.
