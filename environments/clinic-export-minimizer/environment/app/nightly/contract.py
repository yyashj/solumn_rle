"""Vendor column contracts.

contracts/<vendor>_v<N>.json:
    {"vendor": "...", "version": N, "profile": "...",
     "columns": [{"name": "...", "source": "dotted.path", "type": "str|int"}]}
"""

import glob
import json
import os
import re

CONTRACT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "contracts")


class ContractError(ValueError):
    pass


def latest(vendor, contract_dir=CONTRACT_DIR):
    found = []
    for path in glob.glob(os.path.join(contract_dir, f"{vendor}_v*.json")):
        m = re.search(r"_v(\d+)\.json$", path)
        if m:
            found.append((int(m.group(1)), path))
    if not found:
        raise ContractError(f"no contract for {vendor} in {contract_dir}")
    return load(max(found)[1])


def load(path):
    with open(path, encoding="utf-8") as fh:
        contract = json.load(fh)
    names = [c["name"] for c in contract["columns"]]
    if len(names) != len(set(names)):
        raise ContractError(f"{path}: duplicate column names")
    return contract


def to_row(contract, enriched):
    row = {}
    for col in contract["columns"]:
        if col["source"] not in enriched:
            raise ContractError(f"column {col['name']}: source {col['source']} missing from row")
        value = enriched[col["source"]]
        row[col["name"]] = int(value) if col.get("type") == "int" and value is not None else value
    return row


def header(contract):
    return [c["name"] for c in contract["columns"]]
