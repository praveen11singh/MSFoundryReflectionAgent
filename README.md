# Microsoft Foundry Reflection Agent

This sample uses two Microsoft Foundry prompt agents in a reflection loop:

1. A generator creates or revises a customer-facing business document.
2. A critic checks the draft against the task requirements.
3. The generator revises the draft until the critic returns `APPROVED` or the
   maximum number of iterations is reached.

The script is implemented in [msfoundry_reflection_agent.py](msfoundry_reflection_agent.py).

## Prerequisites

- Python 3.10 or later
- An Azure subscription with access to a Microsoft Foundry project
- A model deployment available in that project
- Azure credentials that can access the project and create agent versions

## Setup

Create and activate a virtual environment, then install the dependencies:

```powershell
py -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Authenticate locally with Azure CLI if you are using `DefaultAzureCredential`:

```powershell
az login
```

Create a `.env` file in the project directory:

```dotenv
AZURE_AI_PROJECT_ENDPOINT=https://<resource>.services.ai.azure.com/api/projects/<project>
MODEL_DEPLOYMENT=gpt-5-mini
```

`AZURE_AI_PROJECT_ENDPOINT` is required for the Foundry project. `MODEL_DEPLOYMENT`
defaults to `gpt-5-mini` when it is not set, but it must match a deployment in
the project.

## Run

With the virtual environment activated, run:

```powershell
python .\\msfoundry_reflection_agent.py
```

The sample task is defined in the script. Each iteration prints the generated
draft and the critic feedback. The final output includes whether the draft was
approved and how many iterations were completed.

## Configuration

The following constants in the script control the reflection workflow:

- `MAX_ITERATIONS`: maximum generator/critic cycles, default `4`.
- `APPROVAL_TOKEN`: critic response prefix that ends the loop, default
  `APPROVED`.
- `GENERATOR_INSTRUCTIONS` and `CRITIC_INSTRUCTIONS`: prompts for the two
  Foundry agents.

Each run creates or versions the `reflection-generator` and
`reflection-critic` agents in the configured project.

## Authentication and permissions

The application uses `DefaultAzureCredential`, so it can use Azure CLI
credentials locally and managed identity or other supported credentials in a
hosted environment. The authenticated identity must be permitted to access the
project and create agent versions.

Do not commit `.env` or other files containing credentials. The repository
`.gitignore` excludes local environment files and virtual environments.

## Troubleshooting

- **Authentication errors:** run `az login` and confirm the signed-in account
  has access to the Foundry project.
- **Deployment errors:** verify `MODEL_DEPLOYMENT` exactly matches the model
  deployment name in the project.
- **Endpoint errors:** verify the project endpoint is the project endpoint,
  not only the parent Foundry resource URL.