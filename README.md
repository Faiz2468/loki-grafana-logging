# Loki + Grafana Logging Stack

![Container CI](https://github.com/Faiz2468/loki-grafana-logging/actions/workflows/container.yml/badge.svg)

A local logging and metrics stack on Docker Compose: **Grafana Alloy** collects
container logs, **Grafana Loki** stores them, **Prometheus** scrapes metrics
from the sample app, and **Grafana** queries, visualises and alerts on both. A
small sample app generates realistic log traffic and exposes request metrics so
the dashboards and alerts have something to work on. A GitHub Actions pipeline
builds, scans and publishes the app's container image. It runs on free,
open-source tooling with no cloud account.

## Stack

- **[Grafana Loki](https://grafana.com/oss/loki/)** (3.7.11) - log storage and query engine
- **[Grafana Alloy](https://grafana.com/docs/alloy/)** (v1.22.0) - collector that reads Docker container logs and ships them to Loki
- **[Prometheus](https://prometheus.io/)** (v3.5.0) - scrapes and stores the sample app's metrics
- **[Grafana](https://grafana.com/oss/grafana/)** (13.3.2) - query and visualisation UI, with the Loki and Prometheus data sources, two dashboards and two alert rules all provisioned from files
- **Sample app** (Python) - writes INFO, WARNING and ERROR request logs with random endpoints and latencies, and exposes request count and latency metrics with `prometheus_client`
- **GitHub Actions + Trivy + GHCR** - CI pipeline that builds, vulnerability-scans and publishes the sample app image

## Architecture

```
sample-app + other containers --(logs via Docker socket)--> Alloy --(push API)--> Loki <--(LogQL)--+
                                                                                                  |
sample-app --(/metrics on :8000)<--(scrape every 15s)-- Prometheus <--(PromQL)--------------------+-- Grafana
                                                                                                  |
                                                                                  dashboards + alert rules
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
Anonymous access is enabled, so no login is needed. Prometheus has its own UI
at `http://localhost:9090`.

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

### Logs dashboard

Open **Dashboards** and click **Sample App Logs**. It has five panels:
error and warning counts for the selected time range, average latency per
endpoint, log volume by level, and a live log feed. The latency and volume
panels parse the sample app's log lines with LogQL `pattern` expressions and
aggregate them in one-minute buckets.

![Sample App Logs dashboard](docs/dashboard.png)

![Live log feed panel](docs/dashboard-logs.png)

### Metrics dashboard

Open **Dashboards** and click **Sample App Metrics**. It is built on the
sample app's Prometheus metrics, `sample_app_requests_total` (a counter
labelled by endpoint and status) and `sample_app_request_latency_seconds` (a
histogram labelled by endpoint). Its four panels show:

- request rate per endpoint
- error ratio over 5 minutes
- P95 latency per endpoint, using `histogram_quantile`
- requests by status over 5 minutes

![Sample App Metrics dashboard](docs/dashboard-metrics.png)

### Alert rules

Open **Alerting** and then **Alert rules**. Two rules run every minute:

- **High error count in sample app** (log-based, Loki) fires when the sample
  app logs more than 30 errors within 5 minutes, after staying above the
  threshold for 1 minute.
- **High error ratio in sample app (metrics)** (metrics-based, Prometheus)
  fires when more than 15% of requests fail over 5 minutes, after staying above
  the threshold for 2 minutes.

The metrics rule was tested by temporarily lowering its threshold to 5%. It
moved from inactive to pending to firing, and the threshold was then set back
to 15%.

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

- `docker-compose.yml` defines the five services. Loki, Prometheus and Grafana
  data live in named Docker volumes, so data survives restarts.
- `app/` holds the sample app, its `requirements.txt` and its Dockerfile. The
  app serves metrics on port 8000 inside the Compose network.
- `alloy/config.alloy` discovers containers through the Docker socket, labels
  each log stream with the container name, and pushes it to Loki.
- `prometheus/prometheus.yml` scrapes `sample-app:8000` every 15 seconds.
- `grafana/provisioning/datasources/loki.yml` registers Loki (the default) and
  Prometheus as Grafana data sources with fixed UIDs, so the alert rules can
  reference them.
- `grafana/provisioning/dashboards/dashboards.yml`,
  `grafana/dashboards/app-logs.json` and `grafana/dashboards/app-metrics.json`
  load the dashboards at startup.
- `grafana/provisioning/alerting/alert-rules.yml` defines both alert rules as
  code, so there is no manual setup in the UI.
- `.github/workflows/container.yml` is the build, scan and publish pipeline.

## Limitations

- Grafana runs with anonymous admin access so the demo opens without a login.
  This is for local use only; a real deployment would enable authentication.
- Alloy mounts the Docker socket read-only. That is needed to read container
  logs, but it is sensitive access and a production setup would restrict it.
- Loki uses its default single-instance configuration with local filesystem
  storage, which suits a demo but not production scale. Prometheus likewise
  runs as a single instance with default retention.
- The sample app produces synthetic traffic (random endpoints, latencies and
  errors), and its metrics are recorded by the same loop that writes the logs.
  The numbers do not describe a real service.
- Neither alert rule has a notification channel configured. They show their
  state in Grafana only; a real setup would route alerts to email, Slack or a
  pager.
- The pipeline's Trivy gate only fails on CRITICAL vulnerabilities with an
  available fix, and the third-party actions are pinned to version tags, not
  commit SHAs. A stricter setup would gate on HIGH as well and pin actions to
  commit SHAs.