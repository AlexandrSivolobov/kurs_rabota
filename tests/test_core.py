import hashlib
import json

from core import assemble, make_cid, make_manifest, split_chunks


def test_split_chunks():
    data = b"a" * 10
    assert split_chunks(data, 4) == [b"aaaa", b"aaaa", b"aa"]
    assert b"".join(split_chunks(data, 3)) == data
    assert split_chunks(b"", 4) == []


def test_make_cid():
    assert make_cid(b"hello") == hashlib.sha256(b"hello").hexdigest()
    assert make_cid(b"hello") == make_cid(b"hello")
    assert make_cid(b"hello") != make_cid(b"hellO")


def test_assemble_from_manifest():
    data = b"some file content for the test" * 100
    blocks = {make_cid(c): c for c in split_chunks(data, 50)}
    chunk_cids = [make_cid(c) for c in split_chunks(data, 50)]

    manifest = json.loads(make_manifest("test.txt", len(data), chunk_cids))

    assert manifest["chunks"] == chunk_cids
    assert assemble(manifest, blocks.__getitem__) == data
