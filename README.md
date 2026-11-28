# Adaptive Experimentation Guide

**A practical, approachable way to learn from experiments and decide what to try next.**

I built this little app for the moments when you have a process to improve, several settings to explore, and real-world results to learn from. Instead of guessing your way through every possible combination, define your parameters, record what happened, and let the app recommend promising next experiments.

It works for all kinds of hands-on experimentation: refining a bread recipe, tuning a process, comparing formulations, or exploring any setup with measurable outcomes. You run the experiments; the app helps you keep them organized and make the next choice more informed.

## Try the app

The hosted demo is available at **[experiment-guide-526e4.containers.snapdeploy.app](https://experiment-guide-526e4.containers.snapdeploy.app)**. It may take about a minute to start.

The demo access key is `123`. It is only for trying the hosted demo; do not use it to protect your own deployment or enter sensitive data into the demo.

## How it works

1. **Describe your experiment.** Add continuous, integer, or categorical parameters, then define one or more numeric objectives to maximize or minimize. You can also add linear constraints.
2. **Add results.** Enter runs directly or import them from CSV. You can start with a blank project or continue from a project JSON file.
3. **Choose what to try next.** Ask for a batch of recommendations. Ax begins with a space-filling design and uses observed results to guide later batches.
4. **Learn and iterate.** Review objective plots and predicted outcomes, run the suggested experiments in the real world, then record the results and repeat.

For multiple objectives, the app helps explore trade-offs and shows the pairwise Pareto frontier. Predictions are displayed separately from measured results, so you can see both what has happened and what the model expects.

## Run it yourself

You will need Docker and Docker Compose. From the project directory, set your own access key and start the app:

```sh
APP_ACCESS_KEY='choose-a-private-key' docker compose up --build
```

In PowerShell:

```powershell
$env:APP_ACCESS_KEY = "choose-a-private-key"
docker compose up --build
```

Then open [http://localhost:8765](http://localhost:8765), enter your key, and select **Authorize**. Create a blank project or upload an exported project JSON file.

The Compose configuration falls back to the demo key `123` if `APP_ACCESS_KEY` is not set. Always set your own key before sharing a deployment, and use HTTPS when exposing the app beyond a trusted local environment.

## Keep your work

Projects are held in memory for the current session; the app is not a permanent project store. Download the project as JSON before closing the session or restarting the container, then upload that file to pick up where you left off. You can also replace the active project from **Configuration** by uploading another JSON file.

On **Runs and recommendations**, save each row before leaving the screen or downloading your project. Recommendations use saved observations. Observed rows need valid values for all current parameters before you can generate another batch. CSV imports add runs as separate entries; they are not automatically matched to recommendations.

## A few more details

- Add, edit, and remove runs and recommendations in one table. Best saved observed values are highlighted for each objective, including ties.
- View best-so-far progress over time and, for multiobjective projects, pairwise objective plots with the Pareto frontier.
- Inspect predicted mean and sigma alongside each objective. Predictions are model estimates, not measured results.
- Plotly charts include hover details, zoom and pan controls, and image export. The chart library is bundled with the app, so no CDN is required.

## Development

The app requires Python 3.11 or newer. Install dependencies with Poetry, then run the unit and UI component tests:

```sh
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 poetry run python -m unittest discover -s tests -v
```

The Solara entry point is `gui/app.py`. UI components and session state live in `gui/`; project models and services are in `experiment/`. Project JSON remains compatible with existing schema versions.

## License

This project is released under the [MIT License](LICENSE).
