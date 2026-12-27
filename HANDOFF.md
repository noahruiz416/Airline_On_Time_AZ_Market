# Handoff

The current state of this repository, for the next person or agent. [AGENTS.md](AGENTS.md) explains when to read and update it.

**Updated:** 2026-12-27

## State

`service/` serves two regressions that were refit on recent flights. `POST /predict/takeoff` forecasts from what is known at takeoff, while `POST /predict` is the original six-variable model for flights that landed late. Setting `API_KEY` turns on authentication.

The `Retrain` workflow refits both each month and commits the result. However, it refuses incomplete months and models that are over 10% worse than the current one or the simple rule.

None of this is on `main` yet. The newest branch is `claude/sharp-maxwell-ig09au`, which contains `claude/quirky-cerf-mo3bus`. Start from it until it is merged.

## In progress

| Task | Branch | Who | Where it stands |
| --- | --- | --- | --- |
| None | | | |

## Next

1. Owner: review `claude/sharp-maxwell-ig09au` and merge it into `main`. `Test` runs on the pull request, but `Retrain` cannot run until it is on `main`. The first retraining has nothing to do until BTS publishes November 2026.
2. Owner: decide where the API will run, then set a long random `API_KEY` there.
3. Check the first `Test` run, because it is the first build of the Docker image. After the merge, check the first `Retrain` run. If `main` gets branch protection, the workflow can no longer push to it.
4. Possible improvement: the takeoff model forecast about 2 minutes too low in July and August 2026. A feature for the time of year or the carrier may help. Compare it with the simple rule over several test months.

## Good to know

- BTS publishes about two months behind, and leaves the delay causes blank for arrivals less than 15 minutes late.
- The report in the README describes the original model, trained on 2003 to 2020. The API section describes the current ones.
- The committed model reproduces. Retraining on 2026-12-27 gave the same coefficients and metrics.
- `mae_minutes_simple_rule` is missing from `model.json` until the next retraining, because the model was not saved again only to add it. It is 7.09 minutes for the current test month.
- A sound takeoff model can lose to the simple rule in a stormy month. In December 2022 its average error was 7.92 minutes against 7.76, which is why the check allows 10%.
- A download that is damaged in the middle stays in `.cache/bts` and fails each time. Delete that file and run the training again.
- If someone pushes to `main` while `Retrain` is running, its push is rejected and the run fails. Start it again from the Actions tab.
- Retraining does not update the accuracy figures in the README.
- The API takes no carrier, airport or clock time, so it cannot tell that a flight did not leave from Phoenix or Tucson.

## Log

**2026-12-27, Claude Code, `claude/sharp-maxwell-ig09au`.** Reviewed the entry below. The 422 answers no longer repeat the input, since bytes and half characters still caused a server error. `/health` and the docs now stay open behind `uvicorn --root-path`. In addition, the simple rule check now allows 10%, because it refused December 2022 and January 2023 when we replayed those months. After this, WRITING_STYLE.md was added and the AI-written text was revised to follow it. 31 tests passed on the oldest and newest FastAPI that `requirements.txt` allows, retraining was replayed on 9 real months, and the accuracy figures in the README were recomputed with separate code. The Docker image was not built, and neither workflow has run on GitHub.

**2026-12-27, Claude Code, `claude/sharp-maxwell-ig09au`.** Audited the API, the takeoff forecast and the retraining. Added optional `API_KEY` authentication, fixed a server error on NaN input, made retraining refuse incomplete months and worse models, added simple baselines to the README, and added a workflow that runs the tests and the Docker build on pull requests. The model itself did not change. 27 tests passed, a full retraining on real BTS data reproduced the committed model, and the steps of `Retrain` ran locally against a throwaway remote. The API answered as documented with and without a key. The Docker image was not built, because no Docker daemon was available, and neither workflow has run on GitHub.

**2026-12-27, Claude Code, `claude/quirky-cerf-mo3bus`.** Added the API, then the takeoff forecast and the monthly `Retrain` workflow (commit `b7a2306`). That branch did not update this file, so this entry was written afterwards from its commits.

**2026-12-27, Claude Code, `claude/youthful-allen-b9fidb`.** Added AGENTS.md, this file and a setting that makes Gemini CLI read AGENTS.md, so that different AI tools can share the work. No application code changed. 8 tests passed. Retraining, the live data routes and the Docker image were not tried.
