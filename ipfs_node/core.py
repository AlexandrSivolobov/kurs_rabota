"""Логика без сети и диска: чанки, CID, манифест, сборка файла."""
import hashlib
import json

CHUNK_SIZE = 64 * 1024  # 64 КБ


def make_cid(data):
    """CID — это sha256-хэш содержимого."""
    return hashlib.sha256(data).hexdigest()


def split_chunks(data, size=CHUNK_SIZE):
    """Режем байты на куски одинакового размера (последний может быть меньше)."""
    return [data[i:i + size] for i in range(0, len(data), size)]


def make_manifest(name, size, chunk_cids):
    """Манифест — JSON со списком CID чанков в правильном порядке."""
    manifest = {"name": name, "size": size, "chunks": chunk_cids}
    return json.dumps(manifest, sort_keys=True).encode()


def assemble(manifest, get_block):
    """Склеиваем файл из чанков по манифесту. get_block(cid) возвращает байты блока."""
    return b"".join(get_block(cid) for cid in manifest["chunks"])
