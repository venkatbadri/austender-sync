import os
import json
import requests
import pandas as pd
from datetime import datetime, timedelta, timezone

TARGET_SON = "SON3520191"

end_time = datetime.now(timezone.utc)
start_time = end_time - timedelta(days=7)

start_str = start_time.strftime("%Y-%m-%dT%H:%M:%SZ")
end_str = end_time.strftime("%Y-%m-%dT%H:%M:%SZ")

headers = {
    "User-Agent": "Mozilla/5.0 (compatible; AusTenderSync/1.0)",
    "Accept": "application/json"
}

def fmt_date(iso_str):
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.strftime("%d %b %Y %H:%M:%S")
    except ValueError:
        return iso_str

host = "api.tenders.gov.au"
paths = [
    "ocds/findByDates/contractPublished",
    "ocds/findByDates/contractLastModified"
]

# 1. Collect unique OCIDs from the last 7 days
ocids = set()
for path in paths:
    url = f"https://{host}/{path}/{start_str}/{end_str}"
    while url:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        for rel in data.get("releases", []):
            if rel.get("ocid"):
                ocids.add(rel["ocid"])
        url = data.get("links", {}).get("next")

print(f"Checking full details for {len(ocids)} releases...")

# 2. Fetch full release details so SON3520191 and Category text are included
rows = []
for ocid in ocids:
    detail_url = f"https://{host}/ocds/release/{ocid}"
    res = requests.get(detail_url, headers=headers, timeout=30)
    if res.status_code != 200:
        continue
    release = res.json()

    if TARGET_SON not in json.dumps(release):
        continue

    agency = release.get("buyer", {}).get("name", "")
    supplier_name = ""
    supplier_abn = ""

    for party in release.get("parties", []):
        roles = party.get("roles", [])
        if not agency and ("procuringEntity" in roles or "buyer" in roles):
            agency = party.get("name", "")
        if "supplier" in roles and not supplier_name:
            supplier_name = party.get("name", "")
            for ident in party.get("additionalIdentifiers", []):
                if ident.get("scheme") == "AU-ABN":
                    supplier_abn = ident.get("id", "")

    tender = release.get("tender", {})
    cn_proc_method = tender.get("procurementMethodDetails", "") or tender.get("procurementMethod", "")

    for contract in release.get("contracts", []):
        items = contract.get("items", [])
        category = ""
        item_desc = ""
        if items:
            classification = items[0].get("classification", {})
            category = classification.get("description", "") or classification.get("id", "")
            item_desc = items[0].get("description", "")

        description = contract.get("description", "") or item_desc or contract.get("title", "")

        rows.append({
            "Agency": agency,
            "SON ID": TARGET_SON,
            "SON Title": "Information Communication Technology Provider Arrangement",
            "SON Procurement Method": "Open tender",
            "CN ID": contract.get("id", ""),
            "Supplier Name": supplier_name,
            "Supplier ABN": supplier_abn,
            "Description": description,
            "Category": category,
            "CN Procurement Method": cn_proc_method,
            "Agency Ref. ID": contract.get("title", ""),
            "Start Date": fmt_date(contract.get("period", {}).get("startDate", "")),
            "End Date": fmt_date(contract.get("period", {}).get("endDate", "")),
            "Value (AUD)": contract.get("value", {}).get("amount", 0),
            "Panel Arrangement": "Yes",
            "Panel ID": "PNL2331",
            "Publish Date": fmt_date(contract.get("dateSigned", "")),
            "Last Updated": fmt_date(release.get("date", ""))
        })

columns = [
    "Agency", "SON ID", "SON Title", "SON Procurement Method", "CN ID",
    "Supplier Name", "Supplier ABN", "Description", "Category",
    "CN Procurement Method", "Agency Ref. ID", "Start Date", "End Date",
    "Value (AUD)", "Panel Arrangement", "Panel ID", "Publish Date", "Last Updated"
]

if rows:
    df = pd.DataFrame(rows)
    df = df.drop_duplicates(subset=["CN ID"], keep="last")
    df.to_csv("austender_data.csv", index=False)
    print(f"Saved {len(df)} unique {TARGET_SON} records to austender_data.csv")
else:
    pd.DataFrame(columns=columns).to_csv("austender_data.csv", index=False)
    print(f"No {TARGET_SON} records modified in the last 7 days.")
