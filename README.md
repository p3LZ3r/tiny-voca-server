# tiny-voca-server

A small OpenAI-compatible speech server around [tiny-voca-de](https://github.com/marselnenaj/tiny-voca-de)
(German text-to-speech, ONNX, CPU only). Built for the **Self-hosted** voice provider of a
self-hosted [Rakazo](https://github.com/elie222/rakazo) instance.

## Endpoints

- `GET /health`
- `GET /v1/models`
- `GET /v1/audio/voices` — `DE-F`, `DE-M`
- `POST /v1/audio/speech` — OpenAI shape (`{model, voice, input, response_format}`), answers `audio/mpeg`
- `POST /v1/audio/transcriptions` — 501: the model only speaks. Point Rakazo's transcription server at an STT server.

Everything is also served without the `/v1` prefix.

## Run

```bash
docker build -t tiny-voca-server .
docker run --rm -p 8000:8000 tiny-voca-server
curl -s http://localhost:8000/v1/audio/speech -H 'content-type: application/json' \
  -d '{"voice":"DE-F","input":"Hallo, das ist tiny voca."}' -o out.mp3
```

Model files come from the tiny-voca-de release `v0.2.0` (`tiny-voca-de.onnx` + `tiny-voca-de.json`).
Bump `TINY_VOCA_TAG` to move to another release.

## API key

Set `TINY_VOCA_API_KEY` to require `Authorization: Bearer <key>` (or `x-api-key`) on every route except
`/health`. Leave it unset and the server answers unauthenticated. In Rakazo put the same key into the
voice connection's **API key** field.
