# Loki + Grafana Logging Stack

![Container CI](https://github.com/Faiz2468/loki-grafana-logging/actions/workflows/container.yml/badge.svg)

A local log aggregation and monitoring stack on Docker Compose: **Grafana Alloy**
collects container logs, **Grafana Loki** stores them, and **Grafana** queries,
visualises and alerts on them. A small sample app generates realistic log
traffic so the dashboard and alert have something to work on. A GitHub Actions
pipeline builds, scans and publishes the app's container image. It runs on
free, open-source tooling with no cloud account.

## Stack

- **[Grafana Loki](https://grafana.com/oss/loki/)** (3.4.2) - log storage and query engine
- **[Grafana Alloy](https://grafana.com/docs/alloy/)** (v1.6.1) - collector that reads Docker container logs and ships them to Loki
- **[Grafana](https://grafana.com/oss/grafana/)** (11.5.2) - query and visualisation UI, with the Loki data source, a dashboard and an alert rule all provisioned from files
- **Sample app** (Python) - writes INFO, WARNING and ERROR request logs with random endpoints and latencies
- **GitHub Actions + Trivy + GHCR** - CI pipeline that builds, vulnerability-scans and publishes the sample app image

## Architecture

```
sample-app + other containers --(logs via Docker socket)--> Alloy --(push API)--> Loki <--(LogQL)-- Grafana
                                                                                                      |
                                                                                          dashboard + alert rule
```

## Why Alloy and not Promtail

Promtail is the agent most Loki tutorials still use, but it reached end of
life on March 2, 2026 and receives no further updates. Alloy is Grafana's
supported replacement, so this stack uses it from the start.

## Run it

```bash
docker compose up -d --build
docker compose ps
```

Give Grafana about 30 seconds to start, then open `http://localhost:3000`.
Anonymous access is enabled, so no login is needed.

### Explore the raw logs

Go to **Explore**, switch the query editor to **Code** mode and run:

```
{platform="docker"}
```

Logs from every container on the Docker host appear, along with a log volume
chart. Alloy labels each stream with `platform="docker"` and a `container`
label, so you can narrow the query to one container, for example
`{container="loki-grafana-logging-sample-app-1"}`.

![Log volume over time in Grafana Explore](docs/grafana-volume.png)

![Container logs collected by Alloy in Grafana Explore](docs/grafana-logs.png)

### Dashboard

Open **Dashboards** and click **Sample App Logs**. It has five panels:
error and warning counts for the selected time range, average latency per
endpoint, log volume by level, and a live log feed. The latency and volume
panels parse the sample app's log lines with LogQL `pattern` expressions and
aggregate them in one-minute buckets.

![Sample App Logs dashboard](docs/dashboard.png)

![Live log feed panel](docs/dashboard-logs.png)

### Alert rule

Open **Alerting** and then **Alert rules**. The rule **High error count in
sample app** runs every minute and fires when the sample app logs more than 30
errors within 5 minutes (after staying above the threshold for 1 minute).

To stop everything:

```bash
docker compose down
```

## CI/CD pipeline

`.github/workflows/container.yml` runs whenever the sample app or the workflow
file changes:

1. Builds the sample app image from `app/Dockerfile`.
2. Runs [Trivy](https://github.com/aquasecurity/trivy) and prints HIGH and
   CRITICAL findings as a report.
3. Fails the pipeline if Trivy finds a CRITICAL vulnerability that has a fix
   available.
4. On pushes to `main` only, publishes the image to the GitHub Container
   Registry, tagged `latest` and with the commit SHA.

Pull requests run the build and scan but never publish.

The published image can be pulled with:

```bash
docker pull ghcr.io/faiz2468/loki-sample-app:latest
```

## How it works

- `docker-compose.yml` defines the four services. Loki and Grafana data live
  in named Docker volumes, so logs survive restarts.
- `app/` holds the sample app and its Dockerfile.
- `alloy/config.alloy` discovers containers through the Docker socket, labels
  each log stream with the container name, and pushes it to Loki.
- `grafana/provisioning/datasources/loki.yml` registers Loki as the default
  Grafana data source with a fixed UID, so the alert rule can reference it.
- `grafana/provisioning/dashboards/dashboards.yml` and
  `grafana/dashboards/app-logs.json` load the dashboard at startup.
- `grafana/provisioning/alerting/alert-rules.yml` defines the alert rule as
  code, so there is no manual setup in the UI.
- `.github/workflows/container.yml` is the build, scan and publish pipeline.

## Limitations

- Grafana runs with anonymous admin access so the demo opens without a login.
  This is for local use only; a real deployment would enable authentication.
- Alloy mounts the Docker socket read-only. That is needed to read container
  logs, but it is sensitive access and a production setup would restrict it.
- Loki uses its default single-instance configuration with local filesystem
  storage, which suits a demo but not production scale.
- The sample app produces synthetic traffic (random endpoints, latencies and
  errors), so the numbers do not describe a real service.
- The alert rule has no notification channel configured. It shows its state
  in Grafana only; a real setup would route alerts to email, Slack or a pager.
- The pipeline's Trivy gate only fails on CRITICAL vulnerabilities with an
  available fix, and the third-party actions are pinned to version tags, not
  commit SHAs. A stricter setup would gate on HIGH as well and pin actions to
  commit SHAs.