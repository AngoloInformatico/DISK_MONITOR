# Disk Monitor — WebApp & Desktop Suite per Monitoraggio S.M.A.R.T. (Windows 11)

<p align="center">
  <img src="ICON/icon.png" alt="Disk Monitor Logo" width="96" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Version-v0.1.10-6366f1?style=for-the-badge" alt="Version" />
  <img src="https://img.shields.io/badge/OS-Windows%2011-0078D6?style=for-the-badge&logo=windows11&logoColor=white" alt="Windows 11" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-LICENSE-4f46e5?style=for-the-badge" alt="License" /></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=black" alt="React" />
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/Tailwind%20CSS-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white" alt="Tailwind CSS" />
  <img src="https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white" alt="Vite" />
  <img src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite" />
  <img src="https://img.shields.io/badge/PyInstaller-Standalone%20EXE-FFCA28?style=flat-square&logo=python&logoColor=black" alt="PyInstaller" />
</p>

Applicazione Web & Desktop standalone per **Windows 11** (FastAPI + React + Tailwind CSS + SQLite) progettata per il **monitoraggio in tempo reale**, l'**analisi S.M.A.R.T.** e la **diagnostica hardware** di HDD, SSD SATA, SSD NVMe M.2, unità USB e condivisioni di rete.

---

## Screenshot

### Modalità Dark
![Disk Monitor — Dark Mode](ScreenShot/dark-mode.png)

### Modalità Light
![Disk Monitor — Light Mode](ScreenShot/light-mode.png)

---

## Funzionalità Principali

- **Motore Hardware Windows 11 & Modalità Demo:**
  - Lettura nativa tramite **PowerShell CIM** (`Get-PhysicalDisk`, `Get-Partition`, `Get-Volume`), **WMI S.M.A.R.T.** e integrazione opzionale con `smartctl` (`smartmontools`) per telemetria avanzata.
  - **Modalità Demo/Mock:** attivabile e disattivabile con un clic dalla barra superiore per testare l'interfaccia in totale sicurezza senza privilegi amministrativi o dischi danneggiati reali.
- **Advisor "Human-Friendly" in Italiano:**
  - Semaforo di stato (**OTTIMO**, **ATTENZIONE**, **PERICOLO**, **CRITICO**).
  - Spiegazione chiara dei parametri critici (`Current_Pending_Sector`, `Reallocated_Sector_Ct`, `Offline_Uncorrectable`, `UDMA_CRC_Error_Count`, `Media_Errors`, temperatura).
  - Box **"Cosa Devi Fare Ora"** con azioni prioritizzate e stima rischio.
- **Suite di Test con Avanzamento Live (SSE):**
  - Test S.M.A.R.T. Rapido/Approfondito, Benchmark prestazioni lettura, verifica superficie e deframmentazione HDD Windows.
- **Grafici Storici & Monitoraggio Termico:** andamento 24h, 7 giorni e 30 giorni di Temperatura e Salute salvato in SQLite.
- **Notifiche Proattive:** Email (SMTP), Telegram Bot, Discord Webhook e Browser Push con soglie termiche configurabili.
- **Pianificatore Automatico (Scheduler):** programmazione di scansioni e test periodici in background.
- **Integrazione Desktop Windows 11 & System Tray:** avvio silenzioso in System Tray, riduzione a icona alla chiusura della finestra e avvio automatico con Windows.
- **Report Professionali:** esportazione 1-clic in **PDF**, **JSON** e **CSV**.
- **Glossario Interattivo (`?`):** tooltip e modale di ricerca per tutti i termini tecnici S.M.A.R.T.

---

## Struttura del Progetto

```text
DISK MONITOR/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entrypoint & lifespan
│   │   ├── config.py            # Configurazioni e variabili ambiente
│   │   ├── database.py          # SQLite schema & repository
│   │   ├── models.py            # Modelli Pydantic
│   │   ├── version.py           # Caricamento versione centralizzata da version.json
│   │   ├── routers/             # API REST & SSE (drives, tests, settings, scheduler, nodes)
│   │   └── services/            # Hardware Windows, Mock Data, Advisor, TestRunner, Alerts, Scheduler, Reports, Glossary
│   ├── agent/
│   │   └── remote_agent.py      # Agente leggero per monitoraggio PC Windows in LAN
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── api.ts
│   │   ├── types.ts
│   │   ├── version.ts           # Propagazione versione & copyright da version.json
│   │   └── components/          # Dashboard, DriveCard, DriveDetail, Tabs, Alerts, Scheduler, Nodes, Settings, Copyright, Glossary
│   ├── package.json
│   └── vite.config.ts
├── ICON/                        # Icone applicazione (.ico / .png)
├── ScreenShot/                  # Screenshot Dark & Light della WebApp
├── desktop_launcher.py          # Launcher Desktop Windows + System Tray
├── GeneraExe.py                 # Compilatore automatico standalone dist/DiskMonitor.exe
├── version.json                 # Fonte unica di verità per versione e copyright
├── version_manager.py           # Avanzamento automatico versione al cambio dei sorgenti
├── .env.example
├── LICENSE
└── README.md
```

---

## Installazione e Avvio su Windows 11

### Requisiti
- **Windows 11** (64-bit)
- **Python 3.11+**
- **Node.js 20+** (per compilare o avviare il frontend React/Vite)
- **smartmontools (`smartctl`)**: installato **automaticamente in background al primo avvio** di `DiskMonitor.exe` tramite `winget` (oppure manualmente in sviluppo con `winget install smartmontools.smartmontools`).

### 1. Avvio in Modalità Sviluppo

1. **Avvia il Backend** (in PowerShell; usa *Esegui come Amministratore* per la modalità Hardware Reale):

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8005
```

2. **Avvia il Frontend** in un altro terminale PowerShell:

```powershell
cd frontend
npm install
npm run dev
```

Apri il browser su `http://localhost:5173`.

### 2. Compilazione Eseguibile Standalone (`DiskMonitor.exe`)

```powershell
.\backend\.venv\Scripts\python.exe GeneraExe.py
```

Lo script compila automaticamente il frontend React/Vite e genera `dist\DiskMonitor.exe` con icona, System Tray, privilegi amministrativi UAC e metadati di versione sincronizzati da [`version.json`](version.json).

---

## Gestione Automatica della Versione

La versione dell'applicazione è memorizzata in [`version.json`](version.json) e viene propagata automaticamente a tutti i moduli (backend, frontend, `package.json`, launcher System Tray, metadati di `DiskMonitor.exe` e badge di questo `README.md`):

- Ad ogni modifica dei file sorgenti, eseguendo `python version_manager.py` o `python GeneraExe.py`, la versione avanza automaticamente (`0.1.6` → `0.1.7`, ecc.).
- Se `GeneraExe.py` viene rieseguito più volte senza modificare i sorgenti, l'eseguibile mantiene esattamente la versione corrente.
- Per attivare l'avanzamento automatico anche su ogni `git commit`:
  ```powershell
  git config core.hooksPath .githooks
  ```

---

## Licenza & Copyright

Questo progetto è distribuito secondo i termini del file **[LICENSE](LICENSE)**.

**Created by Alex Lignola - © 2026 DISK MONITOR - All rights reserved.**

- YouTube: https://www.youtube.com/@AngoloInformatico
- GitHub: https://github.com/AngoloInformatico
- Repository GitHub: https://github.com/AngoloInformatico?tab=repositories
