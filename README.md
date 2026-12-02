# Adaptive Experimentation Guide

**A practical, approachable way to learn from experiments and decide what to try next.**

I built this little app for the moments when you have a process to improve, several settings to explore, and real-world results to learn from. Instead of guessing your way through every possible combination, define your parameters, record what happened, and let the app recommend promising next experiments.

It works for all kinds of hands-on experimentation: refining a bread recipe, tuning a process, comparing formulations, or exploring any setup with measurable outcomes. You run the experiments, and the app helps you keep them organized and make the next choice more informed.

## Try the App Demo

The hosted demo is available at **[this webpage](https://experiment-guide-615165638724.europe-west1.run.app/)**. It may take a moment to start.

> I had to put up a secret access key as traffic depleted the quotas too quickly. Ask me in DM for the key to try, or deploy the app in your local Docker or other compatible container runtime.

## Quickstart

The simplest way to run the app locally is to clone or download this repository and use Docker Compose:

```sh
git clone https://github.com/ronmarti/experiment-guide.git
cd experiment-guide
APP_ACCESS_KEY='choose-a-private-key' docker compose up --build
```

In PowerShell, set the key before starting Compose instead:

```powershell
$env:APP_ACCESS_KEY = "choose-a-private-key"
docker compose up --build
```

Prefer Docker without Compose? From the repository directory, build and run the image:

```sh
docker build --target prod-cpu -t experiment-guide .
docker run --rm -p 8765:8765 -e APP_ACCESS_KEY='choose-a-private-key' experiment-guide
```

Open [http://localhost:8765](http://localhost:8765), enter your key, and select **Authorize**. Create a blank project or upload an exported project JSON file.

Choose your own access key. Compose falls back to the demo key `123` if `APP_ACCESS_KEY` is not set. Use HTTPS when exposing the app beyond a trusted local environment.

To cap how many runs one experiment can hold, set `MAX_RUNS_PER_EXPERIMENT` to a positive integer, for example `-e MAX_RUNS_PER_EXPERIMENT=200`. Leave it unset or empty for no limit. Once a project reaches the limit, adding a run, saving a result for a draft or recommendation, or importing a CSV that would exceed it is refused; existing runs can still be edited or deleted. The value is read at startup, and an invalid value stops the app from starting.

### Cloud startup and healthchecks

The image serves HTTP on port `8765` and explicitly disables Docker-level
healthchecks with `HEALTHCHECK NONE`. This avoids an image-defined healthcheck
marking a slow-starting container unhealthy, but does not verify readiness.

Snapdeploy or another hosting platform may still enforce its own startup deadline
and HTTP healthcheck; `HEALTHCHECK NONE` does not disable those. Configure its target port
to `8765`, its HTTP path to `/`, and, if supported, its startup grace period to at
least 300 seconds. Keep the image's default start command unless an override is
required. The `Solara server is starting` log announces startup, not readiness;
if the process actually exits, inspect its exit code and subsequent logs. Docker
healthchecks alone do not stop the container.

An exit code of `137` means the process received `SIGKILL`, commonly because it
exceeded the container's memory limit; confirm this with the host's OOM status
or memory metrics. Increasing healthcheck timeouts cannot fix memory exhaustion.
The CPU image replaces the locked CUDA PyTorch build with the same version's
CPU-only wheel, removes its GPU-only dependencies, verifies the remaining
dependencies, and limits numerical-library threads to one. The lockfile itself
still describes the CUDA build, so the Docker build initially downloads it.
Ax/PyTorch imports are deferred until
recommendations, predictions, or linear-constraint validation need them.
This reduces startup memory, but a 512 MiB container is not guaranteed to support
model fitting. Measure peak memory with representative projects before relying
on that limit.

## How it works

1. **Describe your experiment.** Add continuous, integer, or categorical parameters, then define one or more numeric objectives to maximize or minimize. You can also add linear constraints.
2. **Add results.** Enter runs directly or import them from CSV. You can start with a blank project or continue from a project JSON file.
3. **Choose what to try next.** Ask for a batch of recommendations. Ax begins with a space-filling design and uses observed results to guide later batches.
4. **Learn and iterate.** Review objective plots and predicted outcomes, run the suggested experiments in the real world, then record the results and repeat.

For multiple objectives, the app helps explore trade-offs and shows the pairwise Pareto frontier. Predictions are displayed separately from measured results, so you can see both what has happened and what the model expects.

## Keep your work

Projects are held in memory for the current session, and the app is not a permanent project store. Download the project as JSON before closing the session or restarting the container, then upload that file to pick up where you left off. You can also replace the active project from **Configuration** by uploading another JSON file.

On **Runs and recommendations**, save each row before leaving the screen or downloading your project. Recommendations use saved observations. Observed rows need valid values for all current parameters before you can generate another batch. CSV imports add runs as separate entries, and they are not automatically matched to recommendations.

## A few more details

- Add, edit, and remove runs and recommendations in one table. Best saved observed values are highlighted for each objective, including ties.
- View best-so-far progress over time and, for multiobjective projects, pairwise objective plots with the Pareto frontier.
- Inspect predicted mean and sigma alongside each objective. Predictions are model estimates, not measured results.
- Plotly charts include hover details, zoom and pan controls, and image export. The chart library is bundled with the app, so no CDN is required.

## Practical tips for better experiments

### Keep the search focused

Start with the parameters most likely to affect your result and hold the others fixed. Set realistic ranges and constraints based on what you can actually test. More parameters generally require more observations, and categorical choices can expand the model's input dimensions through encoding.

As a rule of thumb, be especially careful once you have around a dozen parameters or encoded input dimensions. This is not a hard limit, and some problems work well with more, while others are difficult with fewer. The app can help explore combinations that are hard to reason about intuitively, but it is not guaranteed to outperform domain expertise.

### Choose objectives deliberately

If you already know how to trade off multiple measurements, consider combining them into one meaningful score, for example a weighted sum calculated before entering each result. Choose weights and units carefully, and make sure the score reflects what you actually value.

If you are still exploring those trade-offs, define multiple objectives and examine the Pareto frontier. This can reveal different compromises, although exploring a frontier often requires more experiments than optimizing one score. The app shows pairwise frontiers when there are multiple objectives.

### Compare against simple approaches

Random search can be a strong baseline, especially for small search spaces or simple, well-behaved problems. Adaptive optimization is not guaranteed to beat it, particularly when the experiment budget is small or model fitting adds significant overhead. If practical, compare both approaches using the same budget.

### Decide when to stop

Set a budget in advance, whether that means time, money, materials, or a maximum number of runs. Stop when you reach it or when the best observed result is good enough for your needs. The app does not currently provide an automatic early-stopping indication.

Small predicted sigma values at new recommendations may be useful context for an early decision, but they describe uncertainty at those particular points, not the entire search space. They do not prove that unexplored regions are absent or that the optimum has been found. Sigma is the model's uncertainty about the expected outcome, not measurement error, and its reliability depends on the model and data.

## Optimization details

The app delegates candidate generation to Ax and BoTorch. With the currently locked Ax 1.3.1 dependency, it uses Ax's `fast` strategy: initialization followed by model-based Bayesian optimization. The app reconstructs the Ax experiment from saved observations each time it generates recommendations.

### Search space and surrogate model

Your project can combine continuous ranges, inclusive integer ranges, and categorical choices. After initialization, a [Gaussian process](https://en.wikipedia.org/wiki/Gaussian_process) surrogate uses those inputs and observed results to estimate outcomes and uncertainty.

In the locked Ax version's default BoTorch path, a categorical parameter with three or more choices is one-hot encoded: for example, three choices become `[1, 0, 0]`, `[0, 1, 0]`, and `[0, 0, 1]`. Ax represents these as numeric model inputs, without imposing an order on the labels. A two-choice parameter is represented by one numeric input instead. The optimizer may work with continuous values for one-hot inputs internally, but maps its suggestions back to actual choices. Integer parameters are also returned as valid integers.

One-hot encoding increases the number of inputs the model sees, so many choices can make fitting and finding good candidates harder with limited data. There is no universal dimension cutoff for Gaussian processes, and performance depends on the data and problem. See [BoTorch's model documentation](https://botorch.org/docs/models) for more on its surrogate models.

### Scaling to more experiments

The default model for this app's search spaces is BoTorch's exact `SingleTaskGP`. With multiple objectives, Ax can fit independent models, including a `ModelListGP` when the objectives have different observed data. The app does not automatically switch to a sparse inducing-point or variational GP as the number of observations grows.

An exact GP model can still use numerical approximations: GPyTorch may use iterative linear algebra and low-rank matrix decompositions for larger problems instead of relying exclusively on dense Cholesky operations. These techniques do not turn it into an inducing-point model or remove the cost of using the observed data.

As observations accumulate, model fitting and recommendation generation can become slower and use more memory. For context, dense Cholesky-based GP calculations typically require roughly O(n³) time and O(n²) memory for n observations, although actual costs depend on the numerical methods, objectives, and acquisition optimization. The app rebuilds the experiment for each recommendation request and fits a model for prediction previews, so larger projects may make both actions take longer. No fixed observation limit or automatic large-data switch is configured.

As a planning rule of thumb, start monitoring runtime and memory at **several hundred observed runs**, and benchmark your actual project as you approach **1,000 or more**. This is not a tested limit for the app, and an approximate GP may become useful sooner or later depending on the hardware, objectives, and search space. Support for approximate GPs is **TBD** and is not currently available in the app.

### Choosing the next experiments

You choose whether to maximize or minimize each objective, and the app passes those directions to Ax. An **acquisition function** uses the surrogate's predictions and uncertainty to score potential experiments, balancing promising results with learning where the model is uncertain. It is a criterion for choosing the next experiments, not the score you give your results. See [Bayesian optimization](https://en.wikipedia.org/wiki/Bayesian_optimization) and [BoTorch's acquisition-function guide](https://botorch.org/docs/acquisition).

In the locked Ax version, the default model-based acquisition depends on the number of objectives:

- **One:** `qLogNoisyExpectedImprovement` (qLogNEI) seeks expected improvement while accounting for uncertainty in noisy observations.
- **Two to four:** `qLogNoisyExpectedHypervolumeImprovement` (qLogNEHVI) seeks improvement in the hypervolume of the multiobjective Pareto frontier.
- **More than four:** `qLogNParEGO` uses scalarization to make multiobjective acquisition optimization more tractable.

Categorical parameters do not switch the strategy to Thompson sampling, and the app does not expose an acquisition-function setting.

### Initialization and settings

- Ax's initialization budget defaults to **five trials**, with at least **two completed trials** required before model-based optimization. Initialization uses a center point followed by Sobol quasi-random sampling, but when saved observations exist, the app skips the center node.
- Saved observations count toward initialization, so the app does not necessarily generate five new points. If saved observations have missing objective values, the app allows Ax to exceed the initialization budget when needed.
- The default UI batch size is **five recommendations**, and you can choose between 1 and 100.
- The app supplies no fixed random seed. Candidate sequences are therefore not guaranteed to be reproducible across requests.
- The app does not manually set GP kernel, prior, noise, or acquisition-optimizer hyperparameters. Ax/BoTorch selects and fits its default model configuration from the search space and observed data, and these internal settings are not currently configurable in the UI.

## Development

The app requires Python 3.11 or newer. Install dependencies with Poetry, then run the unit and UI component tests:

```sh
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 poetry run python -m unittest discover -s tests -v
```

The Solara entry point is `gui/app.py`. UI components and session state live in `gui/`, and project models and services are in `experiment/`. Project JSON remains compatible with existing schema versions.

## License

This project is released under the [MIT License](LICENSE).
