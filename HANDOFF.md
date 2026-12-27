# Handoff

The current state of this repository, for the next person or agent. [AGENTS.md](AGENTS.md) explains when to read and update it.

**Updated:** 2026-12-27

## State

The regression is refit on recent flights and served by the API in `service/`.

**The API is not on `main` yet.** It is on `claude/quirky-cerf-mo3bus`. Start from that branch until it is merged.

## In progress

| Task | Branch | Who | Where it stands |
| --- | --- | --- | --- |
| Audit the API, the takeoff forecast and the monthly retraining; add optional API key authentication | `claude/sharp-maxwell-ig09au` | Claude Code | Started 2026-12-27 from `claude/quirky-cerf-mo3bus`. |
| Serve the model as an API | `claude/quirky-cerf-mo3bus` | Claude Code | The first version is pushed. That session was still working on 2026-12-27, so check the branch for newer commits. No pull request is open. |

## Next

1. Finish and review `claude/quirky-cerf-mo3bus`, then merge it into `main` if the owner agrees.
2. Decide where the API will run, and add authentication before it is public.

## Good to know

- BTS publishes about two months behind, and leaves the delay causes blank for arrivals less than 15 minutes late.
- The report in the README describes the original model, trained on 2003 to 2020. The API section describes the current one.
- The API has no authentication.

## Log

**2026-12-27, Claude Code, `claude/youthful-allen-b9fidb`.** Added AGENTS.md, this file and a setting that makes Gemini CLI read AGENTS.md, so that different AI tools can share the work. No application code changed. 8 tests passed. Retraining, the live data routes and the Docker image were not tried.
