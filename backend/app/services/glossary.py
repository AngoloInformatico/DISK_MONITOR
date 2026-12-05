"""Interactive glossary of storage & S.M.A.R.T. technical terms in plain Italian."""
from __future__ import annotations

from typing import Dict, List

GLOSSARY_ITEMS: List[Dict[str, str]] = [
    {
        "key": "SMART",
        "term": "S.M.A.R.T.",
        "category": "Generale",
        "short": "Sistema di autodiagnosi integrato nei dischi rigidi e SSD.",
        "detail": "Self-Monitoring, Analysis and Reporting Technology: è un insieme di sensori e contatori interni al disco che registrano temperatura, errori di lettura, usura e ore di funzionamento per prevedere guasti prima che avvengano.",
    },
    {
        "key": "TBW",
        "term": "TBW (Total Bytes Written)",
        "category": "SSD / NVMe",
        "short": "Quantità totale di Terabyte scritti sull'SSD dall'inizio della sua vita.",
        "detail": "Le celle di memoria flash degli SSD sopportano un numero finito di cicli di scrittura. Il produttore garantisce un valore massimo di TBW (es. 600 TBW o 1200 TBW): avvicinarsi a quel limite indica usura avanzata.",
    },
    {
        "key": "TBR",
        "term": "TBR (Total Bytes Read)",
        "category": "SSD / NVMe",
        "short": "Quantità totale di Terabyte letti dal disco.",
        "detail": "Le operazioni di lettura non consumano le celle flash quanto le scritture, ma questo parametro aiuta a capire il carico di lavoro complessivo del disco.",
    },
    {
        "key": "Percentage_Used",
        "term": "Usura Cella / Percentage Used",
        "category": "SSD / NVMe",
        "short": "Percentuale di vita utile già consumata da un SSD NVMe.",
        "detail": "Parte da 0% su un disco nuovo e sale verso 100% man mano che le celle flash si usurano. La salute residua mostrata è tipicamente 100% meno questo valore.",
    },
    {
        "key": "Reallocated_Sector_Ct",
        "term": "Settori Riallocati (ID 5)",
        "category": "Errori & Settori",
        "short": "Aree danneggiate fisicamente che il disco ha sostituito con settori di riserva.",
        "detail": "Quando il disco trova un piccolo blocco difettoso, sposta i dati in un'area di riserva sana. Pochi settori riallocati stabili vanno monitorati; se il numero aumenta rapidamente, il disco si sta guastando.",
    },
    {
        "key": "Current_Pending_Sector",
        "term": "Settori Pendenti / Instabili (ID 197)",
        "category": "Errori & Settori",
        "short": "Settori che il disco fatica a leggere e che attendono di essere riparati o sostituiti.",
        "detail": "È un segnale di pericolo imminente: i dati salvati in questi settori potrebbero essere già illeggibili. Conviene fare subito un backup e poi eseguire un test approfondito.",
    },
    {
        "key": "Offline_Uncorrectable",
        "term": "Settori Non Correggibili (ID 198)",
        "category": "Errori & Settori",
        "short": "Errori gravi di lettura/scrittura che il disco non è riuscito a recuperare.",
        "detail": "Indica un danno fisico concreto alla superficie del disco con alta probabilità di corruzione o perdita di file. Sostituire l'unità appena possibile.",
    },
    {
        "key": "UDMA_CRC_Error_Count",
        "term": "Errori di Comunicazione UDMA CRC (ID 199)",
        "category": "Connessione",
        "short": "Errori nella trasmissione dati tra disco e scheda madre.",
        "detail": "Nella stragrande maggioranza dei casi NON significa che il disco è rotto! Indica quasi sempre un cavo SATA/USB difettoso, allentato o una porta della scheda madre sporca. Il contatore non si azzera, ma cambiando cavo smetterà di salire.",
    },
    {
        "key": "Media_Errors",
        "term": "Media & Data Integrity Errors (NVMe)",
        "category": "Errori & Settori",
        "short": "Errori di integrità rilevati dal controller NVMe.",
        "detail": "Qualsiasi valore superiore a 0 su un SSD NVMe è un campanello d'allarme serio: indica che il controller ha rilevato dati corrotti nella memoria flash.",
    },
    {
        "key": "Power_On_Hours",
        "term": "Ore di Accensione (ID 9)",
        "category": "Utilizzo",
        "short": "Tempo totale in cui il disco è rimasto acceso.",
        "detail": "Aiuta a stimare l'anzianità operativa del dispositivo. Un HDD meccanico può durare tipicamente 30.000-50.000 ore (3-6 anni di uso continuo), ma l'affidabilità varia molto in base a temperatura e vibrazioni.",
    },
    {
        "key": "Temperature",
        "term": "Temperatura Operativa",
        "category": "Termica",
        "short": "Temperatura interna misurata dal sensore del disco.",
        "detail": "Per gli HDD meccanici è ideale restare sotto i 45°C (critico oltre 55°C). Per gli SSD SATA sotto i 55°C, mentre gli NVMe ad alte prestazioni tollerano fino a 65-70°C ma oltre i 70-75°C vanno in thermal throttling e si usurano prima.",
    },
    {
        "key": "Badblocks",
        "term": "Scansione Superficie (Badblocks Read-Only)",
        "category": "Test Diagnostici",
        "short": "Lettura non distruttiva di ogni singolo blocco del disco.",
        "detail": "Verifica che l'intera superficie sia leggibile senza cancellare né modificare alcun dato. Richiede diverse ore su dischi capienti ma scopre settori danneggiati nascosti.",
    },
    {
        "key": "Self_Test",
        "term": "Self-Test Rapido vs Approfondito",
        "category": "Test Diagnostici",
        "short": "Test interni eseguiti direttamente dal firmware del disco.",
        "detail": "Il Test Rapido (~2 min) controlla elettronica, testine e una piccola porzione di dati. Il Test Approfondito (Extended/Long) scansiona tutta la superficie del disco per scovare ogni cluster difettoso.",
    },
    {
        "key": "IOPS",
        "term": "IOPS & MB/s (Benchmark)",
        "category": "Prestazioni",
        "short": "Velocità sequenziale (MB/s) e operazioni casuali al secondo (IOPS).",
        "detail": "Un calo drastico rispetto alle specifiche nominali (es. HDD < 60 MB/s, SSD SATA < 250 MB/s, NVMe < 1500 MB/s) può indicare frammentazione grave, surriscaldamento o degrado della memoria.",
    },
]

SMART_ATTRIBUTE_DESCRIPTIONS_IT: Dict[str, str] = {
    "Raw_Read_Error_Rate": "Tasso di errori hardware in lettura dalla superficie del disco.",
    "Throughput_Performance": "Efficienza generale di trasferimento dati del disco.",
    "Spin_Up_Time": "Tempo medio (ms) necessario ai piatti HDD per raggiungere la velocità di rotazione.",
    "Start_Stop_Count": "Numero di cicli di avvio e arresto del motore del disco.",
    "Reallocated_Sector_Ct": "Numero di settori danneggiati sostituiti con settori di riserva. Valore ideale: 0.",
    "Seek_Error_Rate": "Frequenza di errori nel posizionamento delle testine magnetiche.",
    "Power_On_Hours": "Totale delle ore in cui il disco è rimasto alimentato.",
    "Spin_Retry_Count": "Tentativi falliti di avvio del motore: può indicare problemi meccanici o di alimentazione.",
    "Power_Cycle_Count": "Numero totale di accensioni/spegnimenti completi del disco.",
    "Reported_Uncorrect": "Errori di lettura che non sono potuti essere corretti tramite ECC.",
    "Command_Timeout": "Comandi interrotti per mancata risposta del disco (spesso legato a cavo o alimentatore).",
    "Airflow_Temperature_Cel": "Temperatura del flusso d'aria interno al disco (°C).",
    "Temperature_Celsius": "Temperatura interna del dispositivo (°C).",
    "Hardware_ECC_Recovered": "Errori recuperati automaticamente dal sistema di correzione ECC.",
    "Reallocated_Event_Count": "Numero di operazioni di spostamento dati da settori difettosi a riserva.",
    "Current_Pending_Sector": "Settori instabili in attesa di verifica o riallocazione. Pericolo imminente se > 0.",
    "Offline_Uncorrectable": "Settori non correggibili rilevati in scansione offline. Rischio perdita dati.",
    "UDMA_CRC_Error_Count": "Errori di trasferimento sul cavo SATA/USB: quasi sempre indica cavo difettoso o lento.",
    "Wear_Leveling_Count": "Indicatore di usura delle celle NAND SSD (100 = nuovo, scende verso 0).",
    "Media_Wearout_Indicator": "Vita residua stimata delle celle flash SSD Intel/Crucial.",
    "SSD_Life_Left": "Percentuale di vita residua stimata dell'SSD.",
    "Total_LBAs_Written": "Totale blocchi logici scritti sull'unità (usato per calcolare i TBW).",
    "Total_LBAs_Read": "Totale blocchi logici letti dall'unità (usato per calcolare i TBR).",
    "Percentage_Used": "Percentuale di usura stimata dal controller NVMe (0% = nuovo, 100% = fine vita nominale).",
    "Available_Spare": "Percentuale di blocchi di riserva ancora disponibili sull'NVMe.",
    "Media_and_Data_Integrity_Errors": "Errori di integrità dei dati su SSD NVMe. Valore ideale: 0.",
    "Critical_Warning": "Flag di avviso critico NVMe (0 = nessun avviso).",
    "Unsafe_Shutdowns": "Spegnimenti improvvisi senza chiusura corretta del controller NVMe.",
}


def get_glossary() -> List[Dict[str, str]]:
    return GLOSSARY_ITEMS
