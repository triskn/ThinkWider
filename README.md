![ThinkWider. Find the question you didn’t know to ask.](docs/images/cover.png)

Eight of a creator’s ten viral videos used the same song. You could ask AI what makes the song so effective. **Would you use it again?**

ThinkWider gives you a chance to make that call, change the evidence and see what you missed. After three decisions, you get a question to take into your next AI conversation. Come back a few days later to try the idea in a different setting.

**0.4.0** includes two interactive lessons in English, short follow-up reviews and a local history. Both lessons work offline without an account or a model.

[Run it locally](#run-it-locally) · [Explore both lessons](docs/lesson.md) · [Tiiny Pocket and local AI](#tiiny-pocket-and-local-ai) · [Test results](docs/validation.md)

## Which videos did better?

![The first question about the ten viral videos. You can also start with shopping, plants or advertising.](docs/images/first-look.jpg)

<details>
<summary><strong>Make your choice, then check the numbers</strong></summary>

How often did the creator use the song in videos that went nowhere? Keep the same ten hits and change how many videos the creator posted in each group.

| With the song | Without the song | Higher hit rate |
| --- | --- | --- |
| 8 of 80 (10%) | 2 of 20 (10%) | A tie |
| 8 of 40 (20%) | 2 of 60 (3.3%) | With the song |
| 8 of 90 (8.9%) | 2 of 10 (20%) | Without the song |

The same ten hits fit all three stories. Even with both totals, the comparison alone can’t tell you whether the song caused the difference.

![Changing the first group from 80 to 40 puts videos with the song ahead.](docs/images/experiment.jpg)

</details>

## What did the camera miss?

In the second lesson, a camera takes four photos of a wheel. The yellow dot is at the top in every shot. Can you tell whether the wheel moved?

Change the gap between photos. Watch the same clockwise turn appear to stop, move forward or run backward.

![Four snapshots taken three quarters of a second apart. Follow the yellow dot from top to left to bottom to right.](docs/images/wheel.jpg)

## Come back to Today

The second lesson opens the day after you finish the first. If you missed a question, used a hint or chose **Unsure**, you’ll also get a fresh case that day. Solve all three independently without choosing **Unsure** and your first review comes three days later.

![Today offers a one-question review, a Later button and the second lesson.](docs/images/today.jpg)

Each lesson has further reviews after 7, 14 and 30 days. **History** lets you reopen your first answer and compare it with later attempts. Extra practice keeps your original score intact. **Copy question** puts a prompt on your clipboard. You decide where to use it.

## Run it locally

Use Python 3.9 or later with SQLite. We recommend Python 3.11. Clone this repository or download it from **Code → Download ZIP** and extract it.

```sh
git clone https://github.com/triskn/ThinkWider.git
cd ThinkWider
```

### On a Mac

Open the `tools` folder in Finder and double-click a launcher. Keep its Terminal window open. Press **Control-C** to stop.

| Launcher | What happens |
| --- | --- |
| [Try-ThinkWider.command](tools/Try-ThinkWider.command) | Starts a temporary record. Use **Next day** and **Jump to** to explore the schedule. Stopping the server discards this record. |
| [Start-ThinkWider.command](tools/Start-ThinkWider.command) | Uses real dates and saves progress under `~/Library/Application Support/ThinkWider/0.4-preview`. Open it again to resume. |

Both launchers run on this Mac and disable model requests. To see the next lesson immediately, finish the first three questions in **Try**, choose **Finish**, then **Next day**.

### From a terminal on macOS or Linux

Run these commands from the repository root for a fresh practice calendar.

```sh
data_dir="$(mktemp -d)"
python3.11 -B server.py --host 127.0.0.1 --port 8080 --data "$data_dir" --preview
```

Open [ThinkWider on port 8080](http://127.0.0.1:8080/). Press **A**, **B** or **C** to pick an answer and **Enter** to check it. Stop with **Control-C**. The command-line server leaves the temporary directory for inspection.

For real dates, start with a separate empty directory and omit `--preview`. Reuse that directory with `--resume-only` when you return.

**One installation shares one history.** Anyone with access can view or clear it. Keep the server on loopback and use a separate directory per learner. [Storage, upgrades and privacy](docs/local-model.md#learning-records)

## Tiiny Pocket and local AI

ThinkWider targets **Tiiny Pocket** as a place to run the lesson service, keep progress and optionally host a chat model. The lesson engine grades answers and chooses reviews using fixed rules. On supported mistakes, **Explain my mistake** can ask a configured local model for one thing to check. Coaching is off by default.

This version has been tested locally. A launch through TiinyAgent, platform storage and real Pocket inference still need verification for 0.4.0. See [model setup](docs/local-model.md) and [what we tested](docs/validation.md).

### Run with Docker on ARM64

Use a Docker engine that can run Linux ARM64 containers. The first build needs the pinned base image. For an existing installation, [back up the volume](docs/local-model.md#learning-records) before upgrading.

```sh
docker compose config --quiet
docker buildx build --platform linux/arm64 --load -t tiiny-expand:0.4.0 .
docker compose run --rm --pull never -p 127.0.0.1:19236:8080 tiiny-expand
```

Open [ThinkWider on port 19236](http://127.0.0.1:19236/). The named volume at `/data` keeps progress between runs in the same Compose project. The [Compose file](compose.yaml) labels internal port 8080 for the gateway. The command above adds a local loopback mapping.

## Development

```sh
python3.11 -B -m unittest discover -s tests -v
node --check web/app.js
node --check web/art.js
node --check web/sampling.js
```

[Browser checks and build notes](docs/validation.md#reproduce-the-checks) · [Lesson rules](engine.py) · [Review schedule](learning.py) · [Question bank](curriculum.py) · [Service](server.py) · [Optional coach](coach.py)

If you try a lesson, [tell us](https://github.com/triskn/ThinkWider/issues/new?template=lesson-feedback.md) which question came to mind later, away from the app. Please use fictional examples.

## License

ThinkWider is available under the [MIT License](LICENSE). The bundled DM Sans font has its own [SIL Open Font License](web/OFL.txt).
