# Упрощённое IPFS-хранилище

Два сервиса:

- **ipfs-node** — узел хранилища. Режет файл на чанки по 64 КБ, CID — sha256 содержимого,
  манифест — JSON со списком CID чанков. Блоки и манифесты лежат файлами в `/data`
  (docker volume), поэтому переживают перезапуск контейнера.
- **uploader** — рисует картинку со случайными кругами и загружает её на ноду.

Поднимаются две ноды (`node1`, `node2`). Каждая знает напарника из переменной `IPFS_PEER`.
Если блока нет локально, нода берёт его у напарника и сохраняет себе. После загрузки файла
нода сразу просит напарника скопировать его к себе (`POST /replicate/{cid}`).

## Запуск

```bash
docker compose up -d --build
```

| Сервис   | Адрес                   | Swagger                     |
|----------|-------------------------|-----------------------------|
| uploader | http://localhost:8000   | http://localhost:8000/docs  |
| node1    | http://localhost:8001   | http://localhost:8001/docs  |
| node2    | http://localhost:8002   | http://localhost:8002/docs  |

Пример:

```bash
# сгенерировать картинку и загрузить на node1
curl -X POST http://localhost:8000/upload
# скачать её с node2 по полученному CID
curl -o picture.png http://localhost:8002/files/<cid>
```

## Ручки ipfs-node

- `PUT /files` (multipart, поле `file`) — загрузить файл, вернуть `{"cid": ...}`
- `GET /files/{cid}` — скачать файл
- `GET /manifests/{cid}` — манифест
- `GET /blocks/{cid}` — один блок (только из локального хранилища, для других нод)
- `POST /replicate/{cid}` — скачать файл с напарника к себе

## Тесты

Юнит-тесты (чанки, CID, сборка по манифесту):

```bash
pip install pytest
pytest
```

Интеграционный тест репликации (нужны Docker и curl): загружает файл на node1,
останавливает node1, скачивает файл с node2 и сравнивает с оригиналом.

```bash
./tests/integration_test.sh
```
