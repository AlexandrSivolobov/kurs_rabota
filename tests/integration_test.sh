#!/bin/sh
# Проверка репликации: загрузить на node1, остановить node1, скачать с node2.
set -e
cd "$(dirname "$0")/.."

docker compose up -d --build

# Ждём, пока обе ноды начнут отвечать
for port in 8001 8002; do
  until curl -s "http://localhost:$port/docs" > /dev/null; do sleep 1; done
done

head -c 300000 /dev/urandom > /tmp/ipfs_original.bin

CID=$(curl -s -X PUT -F "file=@/tmp/ipfs_original.bin" http://localhost:8001/files \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['cid'])")
echo "CID: $CID"

docker compose stop node1

curl -s -f -o /tmp/ipfs_downloaded.bin "http://localhost:8002/files/$CID"

docker compose start node1

if cmp -s /tmp/ipfs_original.bin /tmp/ipfs_downloaded.bin; then
  echo "OK: файл с node2 совпадает с оригиналом"
else
  echo "FAIL: файлы различаются"
  exit 1
fi
