# /// script
# dependencies = ["pymongo"]
# ///
"""Restaura o backup do Cosmos (Mongo API) feito na pausa de 2026-07-03.

Uso (depois de recriar a infra com o bicep):
  export COSMOS_CONN=$(az keyvault secret show --vault-name kv-chattcu-dlnd5p \
    --name AZURE-COSMOS-CONNECT-STR --query value -o tsv)
  uv run restore_cosmos.py backup-cosmos-2026-07-03
"""
import os
import sys
from pathlib import Path

from bson.json_util import loads
from pymongo import MongoClient

conn_str = os.environ["COSMOS_CONN"]
backup_dir = Path(sys.argv[1])

client = MongoClient(conn_str)
total = 0
for json_file in sorted(backup_dir.glob("*/*.json")):
    db_name = json_file.parent.name
    coll_name = json_file.stem
    docs = loads(json_file.read_text())
    coll = client[db_name][coll_name]
    if not docs:
        print(f"{db_name}.{coll_name}: vazio, pulando")
        continue
    for doc in docs:
        coll.replace_one({"_id": doc["_id"]}, doc, upsert=True)
    print(f"{db_name}.{coll_name}: {len(docs)} documentos restaurados")
    total += len(docs)
print(f"TOTAL: {total} documentos")
