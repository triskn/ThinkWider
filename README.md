![ThinkWider. Find the question you didn’t know to ask.](docs/images/cover.png)

I can ask AI to explain a concept in seconds. But if I’ve never heard of it, how would I know to ask?

I built **ThinkWider**, a local learning agent for Tiiny Pocket, so you can try an idea before you know its name. Make a decision, change one detail and see whether your answer still holds. Three questions later, you’ll have a new question to ask AI.

[Try the lesson locally](#run-it-locally) · [See how the questions work](docs/lesson.md) · [Check the test results](docs/validation.md)

## Would you use this song again?

Ten of a creator’s videos went viral last month. Eight used the same song. Which group had the higher hit rate?

![The first question. Choose videos with the song, videos without it, or not enough information.](docs/images/first-look.jpg)

<details>
<summary><strong>Make your choice, then open the answer</strong></summary>

The ten hits alone can’t tell you. **How many videos did the creator post with and without the song?** The videos that went nowhere count too.

Suppose the creator posted 100 videos. Keep the same eight hits with the song and two without it.

| With the song | Without the song | Higher hit rate |
| --- | --- | --- |
| 8 of 80 (10%) | 2 of 20 (10%) | A tie |
| 8 of 40 (20%) | 2 of 60 (3.3%) | With the song |
| 8 of 90 (8.9%) | 2 of 10 (20%) | Without the song |

The same ten hits fit all three stories. Even with both totals, the comparison alone can’t tell you whether the song caused the difference.

![Change the number of videos with the song while the ten viral hits stay fixed.](docs/images/experiment.jpg)

</details>

## What happens in a round

Start with **Videos**, **Shopping** or **Plants**. All three teach one idea. The first question asks for your judgment. The second gives you more evidence. Your answer, confidence and hint use help decide what you’ll see next.

You might compare delays on two subway lines. Or you might decide which warehouse should get better packaging. A commuter cares about the chance of a delay. A warehouse manager with one upgrade to spend may care more about how many parcels it saves.

After a mistake, **Explain it another way** opens a prepared example. **Explain my mistake** asks an optional local model for one suggestion based on your attempt. The app calculates the numbers and grades the answer. You can review the round and try up to two more examples without changing your original score.

## Run it locally

This English preview contains one complete lesson. It runs with **Python 3.11 and SQLite**. The lesson works offline without a model or an account.

Clone the repository on macOS or Linux and start the lesson with an empty history.

```sh
git clone https://github.com/triskn/ThinkWider.git
cd ThinkWider
data_dir="$(mktemp -d)"
python3.11 -B server.py --host 127.0.0.1 --port 8080 --data "$data_dir"
```

Open [the lesson in your browser](http://127.0.0.1:8080/). Press **A**, **B** or **C** to select an option and **Enter** to check it. Stop the server with **Control-C**. To resume, run the server command again with the same data directory.

The lesson uses fictional examples. Everyone using one installation shares a single history. Keep the preview on loopback and use a separate test directory for each learner.

## Tiiny Pocket and local AI

ThinkWider is being built for TiinyAgent on Tiiny Pocket. The current source preview is **0.3.1**. An earlier build, **0.3.0**, ran on a Pocket in an isolated test environment. The full TiinyAgent launch, automatic model setup and platform storage still need verification.

[Local model setup and privacy](docs/local-model.md) · [Validation and limitations](docs/validation.md) · [Lesson design](docs/lesson.md)

### Run with Docker on ARM64

Use a Docker engine that can run Linux ARM64 containers. From the repository root, build the image and open a loopback port for local testing.

```sh
docker compose config --quiet
docker buildx build --platform linux/arm64 --load -t tiiny-expand:0.3.1 .
docker compose run --rm --pull never -p 127.0.0.1:19236:8080 tiiny-expand
```

Open [ThinkWider on port 19236](http://127.0.0.1:19236/). The named volume at `/data` keeps the same history when you run the last command again. Use `/readyz` to check that the service can read the lesson and its database.

The [Store configuration](compose.yaml) declares `tiiny.web.port` once, on container port 8080. The device allocates the host port. The local command above supplies its own mapping. Leave the API key unset to try the lesson without AI.

## Development

```sh
python3.11 -B -m unittest discover -s tests -v
node --check web/app.js
node --check web/art.js
```

The [lesson engine](engine.py) chooses questions and grades answers. The [service](server.py) saves progress. The [coach](coach.py) handles optional inference. The web interface bundles its illustrations and [DM Sans](web/OFL.txt).

If you try the lesson, I’d like to hear which question you found yourself asking later, away from the app.

## License

ThinkWider is available under the [MIT License](LICENSE). The bundled DM Sans font has its own [SIL Open Font License](web/OFL.txt).
