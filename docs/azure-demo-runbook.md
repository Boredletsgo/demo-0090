# Azure Services Hands-On Demo Runbook (Login App)

Total Time: ~45 minutes  
Style: Portal-first (visual), then Azure CLI equivalent  
Audience: Beginners to intermediate

## 0) Demo Goals

By the end of this demo, attendees will see how to:
- Organize resources with Resource Groups
- Host a login web app with App Service
- Add a managed SQL database
- Upload and securely share files from Blob Storage
- Run serverless APIs with Azure Functions
- Use Managed Identity + Key Vault for secrets
- Observe app health with Application Insights
- Optionally enable CI/CD with GitHub Actions
- Clean up everything in one command

## 1) Prerequisites

- Azure subscription (Free tier works)
- Azure CLI installed
- VS Code installed
- A small sample app folder ready (Python/Node/.NET)

Open these before the session:
- Azure Portal: https://portal.azure.com
- PowerShell terminal with Azure CLI
- VS Code with the app in `d:\Demo\mock-app`
- This runbook

## 2) Pre-Demo Setup (Before Session)

### Install Azure CLI (if needed)

```powershell
winget install Microsoft.AzureCLI
```

### Login and subscription

```powershell
az login
az account list -o table
az account set --subscription "<Your-Subscription-Name-Or-Id>"
az account show --query "{Name:name, Id:id}" -o table
```

### Set demo variables (PowerShell)

Use a short random suffix to avoid global-name conflicts.

```powershell
$SUFFIX = (Get-Random -Minimum 1000 -Maximum 9999)
$RG = "azure-workshop-rg"
$LOC = "centralindia"
$APP_PLAN = "workshop-plan"
$WEBAPP = "workshop-demo-app-$SUFFIX"
$SQL_SERVER = "workshop-sql-$SUFFIX"
$SQL_DB = "workshop-db"
$STORAGE = "workshopstorage$SUFFIX"    # lowercase, globally unique
$FUNCAPP = "workshop-func-app-$SUFFIX"
$KV = "workshop-kv-$SUFFIX"
$APPINSIGHTS = "workshop-ai-$SUFFIX"
```

## 3) Demo Flow

## DEMO 1 - Resource Group (3 min)

What to say:
"Everything in Azure lives inside a Resource Group. Think of it as a project folder. When the project is done, delete the group and everything goes away."

Portal steps:
1. Portal -> Search "Resource groups" -> + Create
2. Name: `azure-workshop-rg`
3. Region: `Central India`
4. Review + Create -> Create

CLI equivalent:

```powershell
az group create --name $RG --location $LOC
```

Talking point:
"CLI can do in one line what takes several clicks. That is the foundation of automation and IaC."

---

## DEMO 2 - App Service (10 min)

What to say:
"App Service hosts your web app while Azure handles OS patching, SSL, scaling, and runtime management."

### Step 2a - Create App Service plan + Web App

Portal steps:
1. Search "App Services" -> + Create -> Web App
2. Resource Group: `azure-workshop-rg`
3. Name: `workshop-demo-app-<unique>`
4. Runtime: Python 3.11 (or .NET 8 / Node 20)
5. Region: Central India
6. Pricing plan: Free F1
7. Review + Create -> Create
8. Browse the default page

CLI equivalent:

```powershell
az appservice plan create `
  --name $APP_PLAN `
  --resource-group $RG `
  --location $LOC `
  --sku F1 `
  --is-linux

az webapp create `
  --name $WEBAPP `
  --resource-group $RG `
  --plan $APP_PLAN `
  --runtime "PYTHON:3.11"

az webapp browse --name $WEBAPP --resource-group $RG
```

### Step 2b - Deploy login app code

Option A (VS Code):
1. Azure extension -> App Service -> right-click web app -> Deploy to Web App
2. Select folder: `d:\Demo\mock-app` -> confirm deploy

Option B (CLI zip deploy, PowerShell):

```powershell
cd d:\Demo\mock-app
Compress-Archive -Path .\* -DestinationPath .\app.zip -Force

az webapp deploy `
  --resource-group $RG `
  --name $WEBAPP `
  --src-path .\app.zip `
  --type zip
```

After deploy, verify:
1. Open `https://<webapp-name>.azurewebsites.net/login`
2. Login with default demo user:
   - Email: `demo@workshop.com`
   - Password: `Pass@123`
3. Or create a new user from `/register`

### Step 2c - App settings (environment variables)

Portal:
1. App Service -> Configuration -> Application settings
2. Add `SECRET_KEY = <long-random-value>`
3. (Optional for SQL integration) add `DATABASE_URL = <azure-sql-connection-string>`
3. Save (app restarts automatically)

CLI:

```powershell
az webapp config appsettings set `
  --resource-group $RG `
  --name $WEBAPP `
  --settings SECRET_KEY="use-a-long-random-secret"
```

Optional SQL setting:

```powershell
az webapp config appsettings set `
  --resource-group $RG `
  --name $WEBAPP `
  --settings DATABASE_URL="Server=tcp:$SQL_SERVER.database.windows.net,1433;Initial Catalog=$SQL_DB;Persist Security Info=False;User ID=<user>;Password=<password>;MultipleActiveResultSets=False;Encrypt=True;TrustServerCertificate=False;Connection Timeout=30;"
```

Talking point:
"We deployed a full login flow with persistent user data and touched zero servers. That is PaaS value."

---

## DEMO 3 - Azure SQL Database (8 min)

What to say:
"Azure SQL is SQL Server as a managed service. Our app demo uses local SQLite by default for simplicity, and Azure SQL is the production-grade managed database option."

Portal steps:
1. Search "SQL databases" -> + Create
2. Resource Group: `azure-workshop-rg`
3. Database name: `workshop-db`
4. Server: Create new
5. Server name: `workshop-sql-<unique>`
6. Admin login: `workshopadmin`
7. Strong password
8. Location: Central India
9. Compute: Basic (demo-friendly)
10. Review + Create

Networking:
1. Open SQL server resource -> Networking
2. Add client IP
3. Allow Azure services: Yes
4. Save

CLI equivalent:

```powershell
$SQL_ADMIN = "workshopadmin"
$SQL_PWD = "<StrongPassword123!>"

az sql server create `
  --name $SQL_SERVER `
  --resource-group $RG `
  --location $LOC `
  --admin-user $SQL_ADMIN `
  --admin-password $SQL_PWD

az sql db create `
  --resource-group $RG `
  --server $SQL_SERVER `
  --name $SQL_DB `
  --service-objective Basic

# Firewall: your current client IP
$MYIP = (Invoke-RestMethod -Uri "https://api.ipify.org")
az sql server firewall-rule create `
  --resource-group $RG `
  --server $SQL_SERVER `
  --name "AllowMyIP" `
  --start-ip-address $MYIP `
  --end-ip-address $MYIP

# Optional: allow Azure services
az sql server firewall-rule create `
  --resource-group $RG `
  --server $SQL_SERVER `
  --name "AllowAzureServices" `
  --start-ip-address 0.0.0.0 `
  --end-ip-address 0.0.0.0

az sql db show-connection-string `
  --server $SQL_SERVER `
  --name $SQL_DB `
  --client ado.net
```

Quick query (Portal Query Editor):

```sql
CREATE TABLE AppUsers (
    Id INT PRIMARY KEY IDENTITY,
    Name NVARCHAR(100),
    Email NVARCHAR(200)
);

INSERT INTO AppUsers (Name, Email)
VALUES ('Alice', 'alice@demo.com');

SELECT * FROM AppUsers;
```

Talking point:
"In minutes we get a managed relational DB with built-in durability and enterprise security features, ready for app integration."

---

## DEMO 4 - Blob Storage (7 min)

What to say:
"Blob Storage is low-cost, massively scalable object storage for files like media, docs, and backups."

Portal steps:
1. Search "Storage accounts" -> + Create
2. Resource Group: `azure-workshop-rg`
3. Name: `workshopstorage<unique>`
4. Region: Central India
5. Performance: Standard
6. Redundancy: LRS
7. Create

Upload flow:
1. Storage account -> Containers -> + Container
2. Name: `uploads`
3. Access level: Private
4. Upload any file (for example `sample.pdf`)
5. Open blob URL (fails because private)
6. Generate SAS (Read, 1 hour)
7. Open SAS URL -> download works

CLI equivalent:

```powershell
az storage account create `
  --name $STORAGE `
  --resource-group $RG `
  --location $LOC `
  --sku Standard_LRS `
  --kind StorageV2

az storage container create `
  --account-name $STORAGE `
  --name uploads `
  --auth-mode login

az storage blob upload `
  --account-name $STORAGE `
  --container-name uploads `
  --file .\sample.pdf `
  --name sample.pdf `
  --auth-mode login

$EXPIRY = (Get-Date).ToUniversalTime().AddHours(1).ToString("yyyy-MM-ddTHH:mmZ")
az storage blob generate-sas `
  --account-name $STORAGE `
  --container-name uploads `
  --name sample.pdf `
  --permissions r `
  --expiry $EXPIRY `
  --https-only `
  --full-uri `
  --auth-mode login
```

Talking point:
"SAS gives scoped, time-limited access. It is safer than making containers public."

---

## DEMO 5 - Azure Functions (7 min)

What to say:
"Functions are serverless: code runs on demand from triggers. You pay per execution and Azure handles scaling."

Portal quick-create:
1. Search "Function App" -> + Create
2. Resource Group: `azure-workshop-rg`
3. Name: `workshop-func-app-<unique>`
4. Runtime: Python 3.11
5. Region: Central India
6. Hosting: Consumption
7. Create

Create HTTP trigger:
1. Function App -> Functions -> + Create
2. Template: HTTP trigger
3. Name: `HelloWorld`
4. Authorization: Anonymous (demo only)

Sample code:

```python
import azure.functions as func
import json

def main(req: func.HttpRequest) -> func.HttpResponse:
    name = req.params.get('name', 'World')
    return func.HttpResponse(
        json.dumps({"message": f"Hello, {name}! This is serverless!"}),
        mimetype="application/json"
    )
```

CLI equivalent (resource creation):

```powershell
az functionapp create `
  --name $FUNCAPP `
  --resource-group $RG `
  --consumption-plan-location $LOC `
  --runtime python `
  --runtime-version 3.11 `
  --functions-version 4 `
  --storage-account $STORAGE
```

Talking point:
"Scale from zero to burst traffic automatically, without provisioning servers."

---

## DEMO 6 - Identity + Key Vault (5 min)

What to say:
"Hardcoded secrets are a top security risk. Managed Identity eliminates embedded credentials."

Portal steps:
1. App Service -> Identity -> System assigned -> On -> Save
2. Note the Object (principal) ID
3. Create Key Vault: `workshop-kv-<unique>`
4. Add secret: `DB-Password`
5. Grant App Service access to secrets

CLI equivalent:

```powershell
# Enable managed identity on web app
$PRINCIPAL_ID = az webapp identity assign `
  --name $WEBAPP `
  --resource-group $RG `
  --query principalId -o tsv

# Create key vault
az keyvault create `
  --name $KV `
  --resource-group $RG `
  --location $LOC

# Add secret
az keyvault secret set `
  --vault-name $KV `
  --name "DB-Password" `
  --value "SuperSecret123!"

# Grant the web app identity access to read secrets (RBAC model)
$KV_ID = az keyvault show --name $KV --query id -o tsv
az role assignment create `
  --assignee-object-id $PRINCIPAL_ID `
  --assignee-principal-type ServicePrincipal `
  --role "Key Vault Secrets User" `
  --scope $KV_ID
```

Talking point:
"The app now authenticates to Key Vault with its own identity. No plaintext password in code or config."

---

## DEMO 7 - Application Insights (5 min)

What to say:
"Monitoring tells you if your app is healthy in real time and helps you troubleshoot quickly."

Portal steps:
1. App Service -> Application Insights -> Turn on -> Create new -> Apply
2. Wait 2-5 minutes
3. Hit app URL several times (include a bad path for 404)
4. Open App Insights -> Live Metrics, Failures, Logs

KQL sample:

```kusto
requests
| where timestamp > ago(30m)
| summarize count() by resultCode
| render piechart
```

CLI equivalent:

```powershell
az monitor app-insights component create `
  --app $APPINSIGHTS `
  --location $LOC `
  --resource-group $RG
```

Talking point:
"Without telemetry, operations are guesswork. With App Insights, root-cause analysis is much faster."

---

## DEMO 8 - CI/CD with GitHub Actions (Bonus)

What to say:
"Modern delivery means every push can build, test, and deploy automatically."

Prerequisite:
- Your app code must already be in a GitHub repository.
- Demo repository: `https://github.com/Boredletsgo/demo-0090.git`
- If not, skip this section or use the zip deploy fallback from Demo 2b.

Portal steps:
1. App Service -> Deployment Center
2. Source: GitHub
3. Select repo and branch
4. Azure generates workflow YAML in `.github/workflows/`
5. Make a tiny code change and push
6. Show Actions tab and successful run
7. Refresh app and show update

Fallback when repo is not on GitHub yet:
1. Use zip deploy from Demo 2b to deploy the latest code.
2. Explain CI/CD as the next step once the repo is pushed to GitHub.

Talking point:
"You now have repeatable, auditable deployments instead of manual release steps."

---

## 4) Audience Engagement Prompts

- Demo 1: "Why not create resources without a resource group?"
- Demo 2: "What is scaling up vs scaling out?"
- Demo 3: "Why did we add a firewall rule?"
- Demo 4: "When would you use Hot vs Archive tier?"
- Demo 5: "Give one real use case for a timer-triggered function."
- Demo 6: "What risk appears if a connection string leaks?"
- Demo 7: "How would you alert on error rate >5%?"
- Demo 8: "What quality gates should run before deploy?"

## 5) Troubleshooting Quick Reference

| Problem | Quick fix |
|---|---|
| App Service shows default page | Check Deployment Center logs and latest deployment status |
| SQL connection refused | Add client IP under SQL Server networking firewall |
| Blob URL gives 404 | Verify exact container/blob name (case-sensitive) |
| SAS URL not working | Regenerate SAS with valid expiry/timezone |
| Function returns 401 | For demo, set HTTP trigger auth to Anonymous |
| App Insights empty | Wait 2-5 minutes and send fresh traffic |
| CLI says not logged in | Run `az login` and verify subscription |

## 6) CLI Cheat Sheet

```powershell
# Resource Group
az group create --name <name> --location <region>
az group delete --name <name> --yes

# App Service
az appservice plan create --name <plan> --resource-group <rg> --sku F1 --is-linux
az webapp create --name <app> --resource-group <rg> --plan <plan> --runtime "PYTHON:3.11"
az webapp deploy --resource-group <rg> --name <app> --src-path app.zip --type zip

# SQL Database
az sql server create --name <srv> --resource-group <rg> --admin-user <u> --admin-password <p>
az sql db create --resource-group <rg> --server <srv> --name <db> --service-objective Basic

# Storage
az storage account create --name <sa> --resource-group <rg> --sku Standard_LRS
az storage container create --account-name <sa> --name <container>
az storage blob upload --account-name <sa> --container-name <c> --file <path> --name <blob>

# Functions
az functionapp create --name <func> --resource-group <rg> --consumption-plan-location <region> --runtime python

# Key Vault
az keyvault create --name <kv> --resource-group <rg>
az keyvault secret set --vault-name <kv> --name <key> --value <val>

# Monitoring
az monitor app-insights component create --app <name> --resource-group <rg> --location <region>

# Cleanup
az group delete --name <rg> --yes --no-wait
```

## 7) Post-Demo Cleanup

What to say:
"This is why resource groups matter: one command removes everything and avoids surprise costs."

```powershell
az group delete --name $RG --yes --no-wait
```

## 8) Optional 60-Second Closing

"In under an hour, we set up app hosting, database, storage, serverless APIs, secret management, monitoring, and optional CI/CD. This is the modern cloud delivery baseline using managed Azure services."
