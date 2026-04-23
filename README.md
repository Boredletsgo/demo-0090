# Azure Workshop Login App

Small Flask login app with SQLite database for Azure App Service demos.

## Features

- Login page (`/login`)
- Register page (`/register`)
- Protected dashboard (`/dashboard`)
- Session-based auth
- SQLite user database (`app.db`)
- Health endpoint (`/health`)
- Current user API (`/api/me`)

## Default demo credentials

- Email: `demo@workshop.com`
- Password: `Pass@123`

This user is auto-seeded at startup if not present.

## Run locally (PowerShell)

```powershell
cd .\mock-app
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python .\app.py
```

Open: `http://localhost:8000`

Then use:
- `http://localhost:8000/login`
- `http://localhost:8000/register`

## Deploy to Azure App Service (zip deploy)

```powershell
cd .\mock-app
Compress-Archive -Path .\* -DestinationPath .\app.zip -Force

az webapp deploy `
  --resource-group <resource-group> `
  --name <webapp-name> `
  --src-path .\app.zip `
  --type zip
```

## Optional app settings

```powershell
az webapp config appsettings set `
  --resource-group <resource-group> `
  --name <webapp-name> `
  --settings SECRET_KEY="<long-random-secret>"
```

Then browse:
- `https://<webapp-name>.azurewebsites.net/`
- `https://<webapp-name>.azurewebsites.net/login`

## Connect this app to Azure SQL (instructions)

The current app uses SQLite for local simplicity. If you want full Azure SQL integration for the demo, follow these steps.

### 1) Create Azure SQL resources

PowerShell example:

az sql server create \
  --name <sql-server-name> \
  --resource-group <resource-group> \
  --location centralindia \
  --admin-user <admin-user> \
  --admin-password <strong-password>

az sql db create \
  --resource-group <resource-group> \
  --server <sql-server-name> \
  --name <database-name> \
  --service-objective Basic

$MYIP = (Invoke-RestMethod -Uri "https://api.ipify.org")
az sql server firewall-rule create \
  --resource-group <resource-group> \
  --server <sql-server-name> \
  --name AllowMyIP \
  --start-ip-address $MYIP \
  --end-ip-address $MYIP

### 2) Get SQL connection string

az sql db show-connection-string \
  --server <sql-server-name> \
  --name <database-name> \
  --client ado.net

### 3) Set App Service setting

Set one app setting named DATABASE_URL using your SQL Server connection string:

az webapp config appsettings set \
  --resource-group <resource-group> \
  --name <webapp-name> \
  --settings DATABASE_URL="Server=tcp:<sql-server-name>.database.windows.net,1433;Initial Catalog=<database-name>;Persist Security Info=False;User ID=<admin-user>;Password=<strong-password>;MultipleActiveResultSets=False;Encrypt=True;TrustServerCertificate=False;Connection Timeout=30;"

### 4) App code change needed

To actually use Azure SQL, the app must be updated from sqlite3 to a SQL Server driver and connection logic.

Recommended approach for this project:
- Add SQLAlchemy and pyodbc dependencies
- Read DATABASE_URL and switch provider based on environment
- Keep SQLite fallback for local demo mode

If you want, I can implement this migration for you in the app code in the next step.

### 5) Verify in demo

- Open /register and create a user
- Restart the app service
- Login with the same user
- If login still works after restart, data is persisted in Azure SQL
