import json
import os
import re
from urllib.parse import quote

import requests
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import Response

from core import assemble, make_cid, make_manifest, split_chunks

DATA_DIR = os.getenv("DATA_DIR", "data")
PEER = os.getenv("IPFS_PEER", "")  # адрес напарника, например http://node2:8000

os.makedirs(DATA_DIR, exist_ok=True)
app = FastAPI(title="ipfs-node", description="Узел упрощённого IPFS")


def block_path(cid):
    # CID — 64 hex-символа; проверка защищает от путей вида ../../etc
    if not re.fullmatch(r"[0-9a-f]{64}", cid):
        raise HTTPException(400, "Неверный CID")
    return os.path.join(DATA_DIR, cid)


def save_block(data):
    cid = make_cid(data)
    with open(block_path(cid), "wb") as f:
        f.write(data)
    return cid


def get_block(cid):
    """Берём блок с диска, а если его нет — у напарника (и сохраняем себе)."""
    path = block_path(cid)
    if os.path.exists(path):
        with open(path, "rb") as f:
            return f.read()
    if PEER:
        try:
            r = requests.get(f"{PEER}/blocks/{cid}", timeout=10)
            if r.status_code == 200 and make_cid(r.content) == cid:
                save_block(r.content)
                return r.content
        except requests.RequestException:
            pass
    raise HTTPException(404, f"Блок {cid} не найден")


def get_manifest(cid):
    try:
        return json.loads(get_block(cid))
    except ValueError:
        raise HTTPException(400, "Это не манифест")


@app.put("/files", summary="Загрузить файл, вернуть CID")
def put_file(file: UploadFile):
    data = file.file.read()
    chunk_cids = [save_block(chunk) for chunk in split_chunks(data)]
    cid = save_block(make_manifest(file.filename, len(data), chunk_cids))

    # Сразу просим напарника скопировать файл к себе. Если он недоступен — не страшно.
    if PEER:
        try:
            requests.post(f"{PEER}/replicate/{cid}", timeout=30)
        except requests.RequestException:
            pass
    return {"cid": cid}


@app.get("/files/{cid}", summary="Скачать файл по CID")
def get_file(cid: str):
    manifest = get_manifest(cid)
    data = assemble(manifest, get_block)
    name = quote(manifest.get("name") or "file")
    return Response(
        data,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{name}"},
    )


@app.get("/manifests/{cid}", summary="Получить манифест")
def get_manifest_route(cid: str):
    return get_manifest(cid)


@app.get("/blocks/{cid}", summary="Отдать блок (только локальный)")
def get_block_route(cid: str):
    path = block_path(cid)
    if not os.path.exists(path):
        raise HTTPException(404, "Блока нет")
    with open(path, "rb") as f:
        return Response(f.read(), media_type="application/octet-stream")


@app.post("/replicate/{cid}", summary="Скопировать файл с напарника к себе")
def replicate(cid: str):
    manifest = get_manifest(cid)
    for chunk_cid in manifest["chunks"]:
        get_block(chunk_cid)
    return {"ok": True}
