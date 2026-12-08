import os
import requests
import pandas as pd
from datetime import datetime, timedelta, timezone

# Query the last 7 days of modified contracts (fast and avoids AusTender server timeouts)
end_time = datetime.now(timezone.utc)
start_time = end_time - timedelta(days=7)

host = "api.tenders.gov.au"
path = "ocds/findByDates/contractLastModified"
start_str = start_time.strftime("%Y-%m-%dT%H:%M:%SZ")
end_str = end_time.strftime("%Y-%m-%dT%H:%M:%SZ")
url = f"https://{host}/{path}/{start_str}/{end_str}"

headers = {
    "User-Agent": "Mozilla/5.0 (compatible; AusTenderSync/1.0)",
    "Accept": "application/json"
}

all_releases = []
while url:
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    data = response.json()
    all_releases.extend(data.get("releases", []))
    url = data.get("links", {}).get("next")

rows = []
for release in all_releases:
    agency = release.get("buyer", {}).get("name", "")
    supplier_name = ""
    supplier_abn = ""
    for party in release.get("parties", []):
        if "supplier" in party.get("roles", []):
            supplier_name = party.get("name", "")
            for ident in party.get("additionalIdentifiers", []):
                if ident.get("scheme") == "AU-ABN":
                    supplier_abn = ident.get("id", "")
            break

    for contract in release.get("contracts", []):
        rows.append({
            "CN_ID": contract.get("id", ""),
            "OCID": release.get("ocid", ""),
            "Title": contract.get("title", ""),
            "Status": contract.get("status", ""),
            "Value_AUD": contract.get("value", {}).get("amount", 0),
            "Start_Date": contract.get("period", {}).get("startDate", ""),
            "End_Date": contract.get("period", {}).get("endDate", ""),
            "Date_Signed": contract.get("dateSigned", ""),
            "Agency": agency,
            "Supplier": supplier_name,
            "Supplier_ABN": supplier_abn
        })

if rows:
    df = pd.DataFrame(rows)
    df = df.drop_duplicates(subset=["CN_ID"], keep="last")
    df.to_csv("austender_data.csv", index=False)
    print(f"Saved {len(df)} unique records to austender_data.csv")
elif not os.path.exists("austender_data.csv"):
    pd.DataFrame(columns=[
        "CN_ID", "OCID", "Title", "Status", "Value_AUD",
        "Start_Date", "End_Date", "Date_Signed", "Agency", "Supplier", "Supplier_ABN"
    ]).to_csv("austender_data.csv", index=False)
