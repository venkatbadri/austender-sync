import os
import requests
import pandas as pd
from datetime import datetime, timedelta, timezone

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

all_releases = []
for path in paths:
    url = f"https://{host}/{path}/{start_str}/{end_str}"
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
        roles = party.get("roles", [])
        if not agency and ("procuringEntity" in roles or "buyer" in roles):
            agency = party.get("name", "")
        if "supplier" in roles and not supplier_name:
            supplier_name = party.get("name", "")
            for ident in party.get("additionalIdentifiers", []):
                if ident.get("scheme") == "AU-ABN":
                    supplier_abn = ident.get("id", "")

    rel_son_id = ""
    for rel_proc in release.get("relatedProcesses", []):
        if "framework" in rel_proc.get("relationship", []):
            rel_son_id = rel_proc.get("identifier", "")
            break

    tender = release.get("tender", {})
    cn_proc_method = tender.get("procurementMethodDetails", "") or tender.get("procurementMethod", "")

    for contract in release.get("contracts", []):
        son_id = rel_son_id
        for rel_proc in contract.get("relatedProcesses", []):
            if "framework" in rel_proc.get("relationship", []):
                son_id = rel_proc.get("identifier", "")
                break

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
            "SON ID": son_id,
            "SON Title": "Information Communication Technology Provider Arrangement" if son_id == "SON3520191" else "",
            "SON Procurement Method": "Open tender" if son_id else "",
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
            "Panel Arrangement": "Yes" if son_id else "No",
            "Panel ID": "PNL2331" if son_id == "SON3520191" else "",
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
    print(f"Saved {len(df)} unique records to austender_data.csv")
else:
    pd.DataFrame(columns=columns).to_csv("austender_data.csv", index=False)
