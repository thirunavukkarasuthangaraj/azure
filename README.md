# Azure DevOps – Secure Flask App Sample

## Project Structure
```
azure/
├── app/                    # Flask application
│   ├── app.py              # App with security headers, auth, input validation
│   └── requirements.txt
├── tests/
│   └── test_app.py         # Unit + security tests
├── infra/
│   └── main.bicep          # Azure IaC (ACR + Container Apps)
├── Dockerfile              # Multi-stage, non-root user
├── azure-pipelines.yml     # CI/CD pipeline (4 stages)
└── requirements-dev.txt    # Dev/test tools
```

## Pipeline Stages
| Stage | What it does |
|-------|-------------|
| SecurityScan | Bandit (SAST) + Safety (dependency CVEs) |
| Test | Pytest with coverage report |
| Build | Docker build + push to ACR |
| Deploy | Azure Container Apps update |

## Run Locally
```bash
cd azure
pip install -r app/requirements.txt -r requirements-dev.txt

# Run tests
pytest tests/ -v --cov=app

# Run app
API_KEY=mysecret python app/app.py

# Test endpoints
curl http://localhost:8080/
curl -H "X-API-Key: mysecret" http://localhost:8080/api/user/alice
curl -H "X-API-Key: mysecret" -X POST -H "Content-Type: application/json" \
     -d '{"message":"hello"}' http://localhost:8080/api/data
```

## Deploy to Azure

### 1. Create infrastructure
```bash
az login
az group create --name rg-secureapp --location eastus
az deployment group create \
  --resource-group rg-secureapp \
  --template-file infra/main.bicep
```

### 2. Set up Azure DevOps pipeline
1. Go to dev.azure.com → New Project → Pipelines → New Pipeline
2. Connect to your GitHub/Azure Repo
3. Select **Existing YAML** → pick `azure-pipelines.yml`
4. Add these **Pipeline Variables**:
   - `ACR_NAME` – your ACR name (from Bicep output)
   - `RESOURCE_GROUP` – `rg-secureapp`
   - `ACR_SERVICE_CONNECTION` – service connection to ACR
   - `AZURE_SERVICE_CONNECTION` – service connection to subscription
5. Run the pipeline

## Security Features
- **SAST**: Bandit scans Python code for vulnerabilities
- **SCA**: Safety checks dependencies for known CVEs
- **Auth**: API key via environment variable (never hardcoded)
- **Headers**: HSTS, CSP, X-Frame-Options, X-XSS-Protection
- **Input validation**: Regex + length limits on all inputs
- **Non-root Docker**: Container runs as UID 1001
- **Multi-stage Docker**: Minimal runtime image
# azure
