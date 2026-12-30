# Optional local coaching

Both lessons, experiments, scoring and scheduled reviews work without a model. **Explain it another way** opens a prepared explanation immediately. Both Mac launchers and the simulated calendar disable model requests.

## What Tiiny can do

The intended Pocket installation runs the Python service, stores the learning record and can use an already loaded chat model. The 0.4.0 tests used a local HTTP fixture for the model. The TiinyAgent launch, authorization, settings injection and inference route still need a device test.

After you check an eligible wrong answer, **Explain my mistake** asks for one step to try. You can also request help on that mistake from **Review answers** in the current round. The video, shopping and plant questions and the shared application exercises support this option. The two ad-specific questions, the entire wheel lesson and scheduled reviews use prepared explanations only.

The service validates the model’s short suggestion. The lesson supplies the arithmetic and conclusion. A missing setting, timeout, busy service or rejected response leaves the prepared explanation available. Generated suggestions can still be wrong. They never change the grade, the first attempt or the review calendar.

## Connect a test instance

Before enabling coaching, confirm who runs the gateway and where the selected model executes. A private address identifies only the immediate peer. Verify the route to a local model independently, especially on a gateway that can forward requests to cloud services.

Supply the following settings to the backend at startup. Keep credentials outside source files, screenshots, shell history and the browser.

| Setting | Required for coaching |
| --- | --- |
| `TIINY_BASE_URL` | Trusted private API base, with or without a trailing `/v1`. |
| `TIINY_API_KEY` | Runtime credential for the selected endpoint. |
| `TIINY_MODEL` | Exact ID of an already loaded chat model. |
| `TIINY_LOCAL_CONFIRMED` | Set to `1` only after checking the route. This records the operator’s confirmation. The default is off. |

The [Compose file](../compose.yaml) maps `host.docker.internal` to the Docker host. It defaults to `http://host.docker.internal:8800/v1` and supplies no key or model ID. A container’s own loopback normally points back to that container. Keep the confirmation flag off when the endpoint cannot be verified.

The backend checks the selected model with `GET /v1/models` and requests one suggestion with `POST /v1/chat/completions`. It checks that the connected peer is private or loopback and does not follow redirects, load a new model or switch models. After changing configuration, restart the service and reopen the lesson.

The standalone `model_probe.py` diagnostic sends a fixed test prompt. It has no private-address check of its own. Use it only on an independently verified endpoint. The lesson never invokes it.

## What leaves the lesson

On an explicit request, the backend builds a prompt from the current exercise, group names, selected and correct options, confidence, hint use and a teaching instruction. It excludes timestamps, learner identifiers and earlier attempts. The model service controls its own retention policy.

The app caches up to 32 successful replies in process memory. **Copy question** only copies a prepared prompt to the clipboard. Opening a source link in History visits the external reference.

## Learning records

One installation has one shared learning record. Anyone with access to the service can see or clear it. The app has no individual sign-in. Use loopback for local testing and restrict access at the gateway before using any shared environment.

- Checked answers, hints, confidence and review dates live in SQLite. An unchecked choice disappears on reload. The question mark opens time zone settings and a confirmation step for clearing history.
- The daily Mac launcher saves a record under `~/Library/Application Support/ThinkWider/0.4-preview`. Compose mounts a named volume at `/data`. The Mac practice launcher uses a separate temporary folder.
- Before upgrading a 0.3.x record, stop writes, save the previous program or image and back up the entire directory. Try the upgrade on a copy first. Version 0.4.0 migrates the database on startup and keeps the original edition for past answers and unfinished rounds.
- Keep `learning.sqlite3` and the hidden `.thinkwider-volume` marker together. To reopen a record from the command line, use `--resume-only` with the intended directory. The marker detects a database mismatch within the directory. Check the actual volume identity as well.
- If recovery fails, stop writes and preserve the failing copy. To roll back, restore the earlier program and its matching backup together. Keep any newer records separate.

[Back to ThinkWider](../README.md)
