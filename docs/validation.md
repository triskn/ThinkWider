# What we’ve tested

## 0.3.1 · Source preview

This preview uses the name ThinkWider and adds a closing question for each of the two paths through the lesson.

| Check | What we observed |
| --- | --- |
| Lesson and server | All 33 tests in the source preview passed with Python 3.11. They cover scoring, confidence, hints, retries, review, storage, errors and deployment settings. The model tests used test doubles. |
| Browser | We opened Videos, Shopping and Plants at five viewport widths from 320 to 1350 pixels. All 15 opening screens fit horizontally. The check button was visible at both phone sizes. |
| Completing a round | In a development browser, both final decisions produced their own closing question after the third answer. One round kept its 2/3 score after practice and a reload. A clean round on the other path scored 3/3. |
| Missing model | Asking for help without a configured model kept the prepared explanation available. |
| ARM64 Docker build | In a local QEMU guest running Linux ARM64, Buildx built the root Dockerfile using the pinned Python base from cache. Compose started the service as UID 10001. The readiness check passed and the loopback URL served the bundled homepage. |
| Restart and coaching | After removing the first container, we started a new one with the same named volume. It recovered the first wrong answer. An HTTP fixture on the guest host verified model discovery and a coaching request over the Docker bridge. Replaying the explanation used the cache. Practice preserved the original 2/3 score. |

These checks used synthetic answers. The guest used Docker Engine 28.5.2, Buildx 0.39.1 and Compose 5.8.1 without an external network interface. The host fixture supplied a scripted response. The [local test suite](../README.md#development) and [Docker instructions](../README.md#run-with-docker-on-arm64) work without a model.

## 0.3.0 · Earlier Pocket test

On one Tiiny Pocket, the unpacked Linux ARM64 image ran under bubblewrap. The app accessed an already loaded `Qwen/Qwen4-35B-A3B` model on that Pocket. A development computer supplied the browser. The Pocket ran the application and inference.

- Eight scripted rounds exercised both wrong choices on 12 items in a single lesson. The coach returned 24 validated suggestions on 24 uncached requests. All 24 immediate replays came from the cache. Original scores stayed unchanged.
- Median request time was 1,146.5 ms. The nearest-rank 95th percentile was 1,289 ms. Timing included model discovery, generation, validation and the lesson’s calculation. It excluded model loading, the browser and cached replies.
- Three of the 12 pairs had the same opening suggestion for both wrong choices. The app supplies the numbers and conclusion. The test changed several inputs together, so it cannot tell us how much any one input influenced the wording.

This was a delivery test on one model. It tells us nothing about long-term retention or performance on a new lesson.

## Still open

The current image still needs a Pocket test. On the device, we have yet to verify installation through TiinyAgent, access controls, automatic model configuration, gateway routing, recovery from a platform-managed volume and offline launch with the development computer off. Each installation currently has one shared history.

A separate learning test would ask someone to spot the missing evidence days later in a new setting, before seeing a hint. We have no result for that yet.

[Back to ThinkWider](../README.md)
