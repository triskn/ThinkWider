# Optional local coaching

The lesson works with the model settings left empty. Use **Explain it another way** for an immediate, prepared explanation.

**Explain my mistake** appears after a wrong answer and in the current round’s review. It asks a configured local chat model for one step the learner can take. The app checks the response and supplies the arithmetic and conclusion. A timeout or rejected reply leaves the original feedback available.

## Connecting a test instance

Set these values in the backend process environment before starting the service. Use a trusted endpoint for your own Pocket. The computer running the server must be able to reach it. Inside a container, the container’s own loopback usually points back to that container.

| Setting | Meaning |
| --- | --- |
| `TIINY_BASE_URL` | Private model API base, with or without a trailing `/v1` |
| `TIINY_API_KEY` | Runtime credential for that endpoint. Keep it outside source files, the browser and screenshots. |
| `TIINY_MODEL` | Optional ID of an already loaded chat model |

In Compose, `host.docker.internal` maps to the Docker host. The default gateway is `http://host.docker.internal:8800/v1`. The device can override it at startup. There is no built-in API key. An empty key leaves coaching disabled, even when the gateway address is present.

Use a gateway configured for local inference. A private network address only identifies the immediate connection. If the gateway also offers cloud models, verify its routing and pin the intended local model before asking for help.

The coach uses `GET /v1/models` to select a loaded model and `POST /v1/chat/completions` to request a single reply. Without a pinned ID it looks for `supports_chat: true`. It does not load or switch models. The coach checks that the connected peer uses a private or loopback address. Verify who controls the endpoint before setting credentials.

The standalone `model_probe.py` diagnostic sends a fixed test prompt. It has no private-address check of its own. The lesson never invokes it.

## What is shared

The backend builds a prompt from the current exercise, selected and correct options, confidence and hint use. The prompt leaves out learner identifiers, timestamps and previous answers. The configured model service determines its own retention behavior.

The app keeps up to 32 successful coaching replies in process memory. The local SQLite file holds submitted choices, hints and progress. Everyone with access to the same installation shares that record. The preview is intended for a single learner in a private environment.

[Back to ThinkWider](../README.md)
