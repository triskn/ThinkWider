# ThinkWider 0.4.0 verification

This source preview has two English lessons and a calendar of follow-up reviews. We used synthetic answers, disposable databases, local HTTP fixtures and mocks. We advanced a test clock to check the review calendar.

## Local results

| Check | What we observed |
| --- | --- |
| Source suite | All 64 tests in this public tree passed on macOS with Python 3.11.15. No tests were skipped. |
| Decisions | We tried all 27 three-key sequences in each of four starting settings. The four perfect sequences differed. The tests also checked both branches of the wheel lesson and the positions in all three camera experiments. |
| Calendar | Simulated dates covered each lesson’s 30-day review, missed windows, deferral, time zones, priority, hints and extra practice. A stale request for a hint could not change the next lesson. |
| Storage | Tests covered competing submissions, repeated requests, restart, a missing or mismatched database, legacy answers and failures during a transaction. A separate check used six synthetic databases produced by the 0.3.0 and 0.3.1 servers. All 20 checked answers, the current questions and hints matched after upgrade and after reopening the databases. |
| Browser | Chrome 159 ran both an independent path and a confident-mistake path through a simulated eighth day. We checked 320, 390, 768 and 1280 pixel widths, including the history view, practice, reconnection and a second tab with stale progress. |
| Optional coach | Local HTTP fixtures and mocks exercised missing settings, access denial, an unavailable model, a busy service, timeouts, rejected content and cached replies. The app kept the checked answer intact. |
| Linux ARM64 | The offline builder verified the pinned base layers, architecture, runtime metadata and packaged source bytes. It assembled the 0.4.0 image archive on the Mac. |

The illustrations and screenshots in this repository use the app’s own assets. The screenshots show a local browser with a synthetic record and a simulated date. The narrow viewport is browser emulation.

## Still open

We have not run this build in a Linux ARM64 container or on Tiiny Pocket. TiinyAgent installation, authorization, gateway routing, real model inference, platform-managed storage and a cold start with the development computer off remain unverified. We have no natural-day retention or learning outcome data.

For historical results, see [the earlier 0.3.1 container and 0.3.0 Pocket checks](https://github.com/triskn/ThinkWider/blob/7e93e6ad33ab2bd90926753429ffce984ef988d0/docs/validation.md). Those results apply only to the builds named there.

## Reproduce the checks

Run the [unit tests and syntax checks](../README.md#development) from the repository root. The optional browser test requires Chrome, Node.js and `playwright-core`. We used Node 22.22.3 and playwright-core 1.64.0. The following example keeps its test dependency in a temporary directory.

```sh
work="$(mktemp -d)"
npm install --prefix "$work" --no-save playwright-core@1.64.0
NODE_PATH="$work/node_modules" PYTHON=python3.11 node tests/browser_04.cjs
```

The browser test starts disposable loopback servers. To test a staged Mac folder, use a new destination.

```sh
python3.11 -B tools/stage_preview.py "$work/ThinkWider"
NODE_PATH="$work/node_modules" PYTHON=python3.11 THINKWIDER_ROOT="$work/ThinkWider" node tests/browser_04.cjs
```

For an archive inspection without a Docker daemon, fetch the pinned base once, then rebuild from the cache.

```sh
python3.11 -B tools/build_image.py --fetch-only
python3.11 -B tools/build_image.py --offline
```

The archive goes to `dist/` and its local manifest to `runs/M1/0.4.0/image.json`. For a runtime check on a compatible engine, use the [Docker instructions](../README.md#run-with-docker-on-arm64).

[Back to ThinkWider](../README.md)
