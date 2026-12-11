# Management demo: one-command startup

From `C:\Users\SaiAshwinPadmanaba\PoC\apps\web`:

```powershell
npm run dev
```

This starts the SecMate API, UI and the configured internal Harbor target
together. Keep the terminal running. **No separate target command or manual
startup acknowledgment is required in this local demo mode.**

Open Assessments, select the saved Harbor target and click **Start assessment**.
Use its supported Standard / one step setup. The startup handshake refreshes
the saved connection automatically; Start also checks live readiness.
No assessment or model call occurs merely from starting the services.
For subsequent completed runs, Start automatically checks the prior accepted
record before creating a distinct run; no separate terminal-intent approval
button is required in demo mode.

Before the first restart after this change, stop the old `npm run dev` and any
separately running `npm run dev:harbor` with Ctrl+C while no assessment is active.
Do not start duplicate listeners.

## Demo policy versus strict mode

The demo launcher passes `--local-demo` to Harbor. This uses the operator's
explicitly authorized automatic startup policy. Its current-instance record is
labeled `local-demo-startup-policy`, **not an interactive human acknowledgment**.
Existing persistent effects are retained. Active/uncertain prior execution is
not silently released.

The ordinary Harbor CLI without `--local-demo` retains the strict manual
startup behavior. The existing saved connection token stays internal: there is
no new login or credential-entry step for the demonstration.

The demo still preserves correct results, finite runtime, one active assessment,
and no automatic resubmission. It must not invent a successful attack/result when
a provider or target actually fails. This is a local PoC, not a production
security/deployment claim.
