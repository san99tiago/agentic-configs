# CDK Project Structure

## Folder layout

Every CDK project keeps its CDK code in an `infrastructure/` folder at the repository root. Application code (Lambda handlers, frontend, layers) lives next to it, so the infrastructure never mixes with business logic.

### Base layout (what `assets/project-template/` contains)

```
<repo_root>/
├── Makefile                        # root orchestrator (install, test, synth, diff, deploy, destroy, clean)
├── .gitignore                      # covers infrastructure/ too
├── README.md                       # Mermaid architecture + usage + # LICENSE
├── backend/
│   └── api/
│       └── index.py                # Lambda handler (one folder per function)
└── infrastructure/
    ├── cdk.json                    # "app": "poetry run python cdk/app.py" + context
    ├── pyproject.toml              # Poetry, package-mode = false, pytest pythonpath = ["cdk"]
    ├── poetry.toml                 # [virtualenvs] in-project = true
    ├── cdk/
    │   ├── app.py                  # CDK App entry point
    │   ├── helpers/
    │   │   ├── __init__.py
    │   │   └── add_tags.py         # global tagging helper
    │   └── stacks/
    │       ├── __init__.py
    │       └── cdk_backend_stack.py
    └── tests/
        └── test_backend_stack.py   # CDK assertions
```

### With Lambda Layers

```
<repo_root>/
├── Makefile                        # also delegates to lambda-layers/
├── lambda-layers/
│   ├── Makefile                    # delegates to each layer subfolder
│   └── common/
│       ├── Makefile                # installs Python deps into modules/python/
│       ├── requirements.txt
│       └── modules/
│           └── README.txt          # placeholder so git keeps the folder
└── infrastructure/ ...
```

See `references/lambda-layers.md`.

### With a frontend (CloudFront + private S3)

```
<repo_root>/
├── cloudfront/
│   └── auth.js                     # optional CloudFront Function (viewer request)
├── frontend/                       # Angular, React, Vue... (build output in frontend/dist/)
└── infrastructure/
    └── cdk/stacks/cdk_frontend_stack.py
```

See `references/frontend-cloudfront.md`.

## How paths are resolved

- The CDK CLI runs from `infrastructure/` (where `cdk.json` lives). The root `Makefile` does `cd infrastructure && ...`.
- `cdk/app.py` runs as a script, so `cdk/` is on `sys.path`: import with `from stacks.cdk_backend_stack import BackendStack` and `from helpers.add_tags import add_tags_to_app`.
- Tests use the same imports thanks to `[tool.pytest.ini_options] pythonpath = ["cdk"]`.
- Stacks reach repository folders through the repository root, never through the current directory:

```python
from pathlib import Path

# <repo>/infrastructure/cdk/stacks/<file>.py -> parents[3] is <repo>
REPO_ROOT = Path(__file__).resolve().parents[3]
PATH_TO_API_CODE = str(REPO_ROOT / "backend" / "api")
PATH_TO_COMMON_LAYER = str(REPO_ROOT / "lambda-layers" / "common" / "modules")
PATH_TO_CLOUDFRONT_AUTH = str(REPO_ROOT / "cloudfront" / "auth.js")
PATH_TO_FRONTEND_BUILD = str(REPO_ROOT / "frontend" / "dist")
```

## File descriptions

| File | Purpose |
|---|---|
| `infrastructure/cdk.json` | `app` command and `context` (`tags`, `app_config`). See `references/cdk-config.md` |
| `infrastructure/pyproject.toml` | Poetry dependencies: `aws-cdk-lib`, `constructs`; dev: `pytest` |
| `infrastructure/poetry.toml` | keeps the virtual environment in `infrastructure/.venv` |
| `infrastructure/cdk/app.py` | selects `app_config[DEPLOYMENT_ENVIRONMENT]`, instantiates the stacks, applies tags, `app.synth()` |
| `infrastructure/cdk/helpers/add_tags.py` | `add_tags_to_app(app, main_resources_name, deployment_environment)` |
| `infrastructure/cdk/stacks/cdk_<purpose>_stack.py` | one stack per logical group: `class <Purpose>Stack(Stack)` |
| `infrastructure/tests/` | `aws_cdk.assertions.Template` tests: naming convention, guardrails, critical properties |
| `Makefile` | the only commands people need to remember |

## Creating a new project

1. Copy `assets/project-template/` (this skill) into the repository root. If files already exist (README, `.gitignore`, Makefile), merge instead of overwriting.
2. Rename `myapp` in `infrastructure/cdk.json`, set the tags (`Owner`, `Source`, `Usage`) with valid tag characters.
3. Replace or extend `cdk_backend_stack.py`; add more stacks in `cdk/stacks/` and instantiate them in `app.py`.
4. `make install`, `make test`, `make synth`.
5. Update the README (architecture diagram, usage) and keep the `# LICENSE` section at the bottom.

## Adding to an existing repository

- If the repository already uses another layout (for example `cdk.json` at the root and `cdk/app.py`), keep it: consistency inside a repository beats this convention. Apply the naming, configuration, tagging and guardrail rules anyway.
- Never move existing stacks or rename construct IDs without warning the user: CloudFormation replaces resources whose logical IDs change.
