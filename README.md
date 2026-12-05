<div align="center">

<img src="ICON/icon.png" alt="Disk Monitor Logo" width="104" />

# Disk Monitor

**WebApp & Desktop Suite per il monitoraggio S.M.A.R.T. e la diagnostica storage su Windows 11**

<p>
  <img src="https://img.shields.io/badge/Version-v0.1.10-6366f1?style=for-the-badge" alt="Version" />
  <img src="https://img.shields.io/badge/OS-Windows%2011-0078D6?style=for-the-badge&logo=windows11&logoColor=white" alt="Windows 11" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-LICENSE-4f46e5?style=for-the-badge" alt="License" /></a>
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=black" alt="React" />
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/Tailwind%20CSS-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white" alt="Tailwind CSS" />
  <img src="https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white" alt="Vite" />
  <img src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite" />
  <img src="https://img.shields.io/badge/PyInstaller-Standalone%20EXE-FFCA28?style=flat-square&logo=python&logoColor=black" alt="PyInstaller" />
</p>

<p>
  <a href="#-screenshot">Screenshot</a> •
  <a href="#-funzionalità-principali">Funzionalità</a> •
  <a href="#-installazione-e-avvio-su-windows-11">Installazione</a> •
  <a href="#-compilazione-eseguibile-standalone">Compilazione EXE</a> •
  <a href="#-gestione-automatica-della-versione">Versioning</a> •
  <a href="#-licenza--copyright">Licenza</a>
</p>

</div>

---

## 📸 Screenshot

<table>
  <tr>
    <td align="center" width="50%">
      <strong>🌙 Modalità Dark</strong><br /><br />
      <img src="ScreenShot/dark-mode.png" alt="Disk Monitor — Dark Mode" />
    </td>
    <td align="center" width="50%">
      <strong>☀️ Modalità Light</strong><br /><br />
      <img src="ScreenShot/light-mode.png" alt="Disk Monitor — Light Mode" />
    </td>
  </tr>
</table>

---

## ✨ Funzionalità Principali

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🖥️ Motore Hardware Windows 11 & Demo</h3>
      Lettura nativa tramite <strong>PowerShell CIM</strong> (<code>Get-PhysicalDisk</code>, <code>Get-Partition</code>, <code>Get-Volume</code>), <strong>WMI S.M.A.R.T.</strong> e integrazione con <code>smartctl</code>.<br /><br />
      <strong>Modalità Demo/Mock</strong> attivabile con 1 clic per testare la UI in totale sicurezza senza privilegi amministrativi o dischi danneggiati reali.
    </td>
    <td width="50%" valign="top">
      <h3>🧠 Advisor "Human-Friendly" in Italiano</h3>
      Semaforo immediato: 🟢 <strong>OTTIMO</strong> • 🟡 <strong>ATTENZIONE</strong> • 🟠 <strong>PERICOLO</strong> • 🔴 <strong>CRITICO</strong>.<br /><br />
      Traduce parametri critici (<code>Current_Pending_Sector</code>, <code>Reallocated_Sector_Ct</code>, <code>Offline_Uncorrectable</code>, <code>UDMA_CRC_Error_Count</code>, <code>Media_Errors</code>) nel box <strong>"Cosa Devi Fare Ora"</strong> con azioni prioritizzate.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🧪 Suite di Test Live (SSE)</h3>
      Test S.M.A.R.T. Rapido e Approfondito, Benchmark velocità di lettura, verifica superficie e deframmentazione HDD Windows con log e barra di avanzamento in tempo reale.
    </td>
    <td width="50%" valign="top">
      <h3>📈 Grafici Storici & Monitoraggio Termico</h3>
      Storico <strong>24 ore, 7 giorni e 30 giorni</strong> di temperatura e salute salvato automaticamente in <strong>SQLite</strong>, con filtri rapidi cliccabili direttamente dalle card KPI.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔔 Notifiche Proattive & Registro Avvisi</h3>
      Avvisi automatici via <strong>Email (SMTP)</strong>, <strong>Telegram Bot</strong>, <strong>Discord Webhook</strong> e <strong>Browser Push</strong> con soglie termiche personalizzabili e gestione cronologia avvisi.
    </td>
    <td width="50%" valign="top">
      <h3>🗓️ Pianificatore Automatico (Scheduler)</h3>
      Pianificazione di scansioni e test diagnostici periodici in background con invio automatico del riepilogo su Telegram al termine del test.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🪟 Integrazione Desktop & System Tray</h3>
      Eseguibile standalone <code>DiskMonitor.exe</code> con icona in <strong>System Tray</strong>, riduzione a icona alla chiusura della finestra, avvio automatico con Windows e installazione automatica di <code>smartmontools</code> al primo utilizzo.
    </td>
    <td width="50%" valign="top">
      <h3>📄 Report Professionali & Glossario S.M.A.R.T.</h3>
      Esportazione 1-clic in <strong>PDF</strong>, <strong>JSON</strong> e <strong>CSV</strong>, più un <strong>Glossario Interattivo (?)</strong> integrato con tooltip e ricerca su tutti i termini tecnici S.M.A.R.T.
    </td>
  </tr>
</table>

---

## 💻 Installazione e Avvio su Windows 11

### Requisiti

| Componente | Versione / Dettagli | Obbligatorio |
| :--- | :--- | :---: |
| **Sistema Operativo** | Windows 11 (64-bit) | ✅ Sì |
| **Python** | 3.11+ *(non richiesto se usi `DiskMonitor.exe`)* | 🛠️ Solo sviluppo |
| **Node.js** | 20+ *(non richiesto se usi `DiskMonitor.exe`)* | 🛠️ Solo sviluppo |
| **smartmontools** (`smartctl`) | Installato **automaticamente al primo avvio** di `DiskMonitor.exe` via `winget` | ⚡ Automatico |

> [!TIP]
> Se vuoi usare l'app su altri PC Windows 11 **senza installare Python né Node.js**, scarica direttamente **`DiskMonitor.exe`** dalla sezione **Releases** di GitHub.

### Avvio in Modalità Sviluppo

1. **Avvia il Backend** *(in PowerShell come Amministratore per la modalità Hardware Reale)*:
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   uvicorn app.main:app --host 127.0.0.1 --port 8005
   ```

2. **Avvia il Frontend** in un secondo terminale PowerShell:
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

3. Apri il browser su **`http://localhost:5173`**.

---

## 📦 Compilazione Eseguibile Standalone

```powershell
.\backend\.venv\Scripts\python.exe GeneraExe.py
```

Lo script esegue automaticamente:
1. Verifica e sincronizzazione della versione da [`version.json`](version.json).
2. Compilazione di produzione del frontend React/Vite (`frontend/dist`).
3. Generazione di **`dist\DiskMonitor.exe`** con icona, System Tray, privilegi UAC e metadati di versione Windows incorporati.

---

## 🔢 Gestione Automatica della Versione

La versione è centralizzata in [`version.json`](version.json) e propagata automaticamente a tutto il progetto tramite [`version_manager.py`](version_manager.py):

| Destinazione | Propagazione Automatica |
| :--- | :--- |
| **Backend FastAPI** | `backend/app/version.py` (`/api/health`, `/api/system/version`) |
| **Frontend React / Vite** | `frontend/src/version.ts`, `frontend/package.json`, sidebar e vista Copyright |
| **Desktop Launcher & Tray** | `desktop_launcher.py` (tooltip e menu System Tray) |
| **Eseguibile Windows** | Metadati `FileVersion`, `ProductVersion` e `LegalCopyright` in `DiskMonitor.exe` |
| **Documentazione** | Badge versione in cima a questo `README.md` |

> [!NOTE]
> Ad ogni modifica dei sorgenti la versione avanza automaticamente (`0.1.6` → `0.1.7` → `0.1.10`, ecc.). Se `GeneraExe.py` viene rieseguito più volte **senza modificare i sorgenti**, l'eseguibile mantiene esattamente la versione corrente.

Per attivare l'avanzamento automatico anche su ogni `git commit`:

```powershell
git config core.hooksPath .githooks
```

---

## 📂 Struttura del Progetto

<details>
<summary><strong>Espandi l'albero completo dei file</strong></summary>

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

</details>

---

## © Licenza & Copyright

<div align="center">

Questo progetto è distribuito secondo i termini del file **[LICENSE](LICENSE)**.

**Created by Alex Lignola - © 2026 DISK MONITOR - All rights reserved.**

<p>
  <a href="https://www.youtube.com/@AngoloInformatico">
    <img src="https://img.shields.io/badge/YouTube-@AngoloInformatico-FF0000?style=for-the-badge&logo=youtube&logoColor=white" alt="YouTube" />
  </a>
  <a href="https://github.com/AngoloInformatico">
    <img src="https://img.shields.io/badge/GitHub-AngoloInformatico-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub" />
  </a>
  <a href="https://github.com/AngoloInformatico?tab=repositories">
    <img src="https://img.shields.io/badge/GitHub-Repositories-4f46e5?style=for-the-badge&logo=github&logoColor=white" alt="GitHub Repositories" />
  </a>
</p>

</div>
