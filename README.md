# Loki + Grafana Logging Stack

A local log aggregation stack on Docker Compose: **Grafana Alloy** collects
container logs, **Grafana Loki** stores them, and **Grafana** queries them.
It runs on free, open-source tooling with no cloud account.

## Stack

- **[Grafana Loki](https://grafana.com/oss/loki/)** (3.4.2) - log storage and query engine
- **[Grafana Alloy](https://grafana.com/docs/alloy/)** (v1.6.1) - collector that reads Docker container logs and ships them to Loki
- **[Grafana](https://grafana.com/oss/grafana/)** (11.5.2) - query and visualisation UI, with Loki pre-provisioned as the default data source

## Architecture

```
Docker containers --(logs via Docker socket)--> Alloy --(push API)--> Loki <--(LogQL)-- Grafana
```

## Why Alloy and not Promtail

Promtail is the agent most Loki tutorials still use, but it reached end of
life on March 2, 2026 and receives no further updates. Alloy is Grafana's
supported replacement, so this stack uses it from the start.

## Run it

```bash
docker compose up -d
docker compose ps
```

Then open Grafana at `http://localhost:3000`, go to **Explore**, switch the
query editor to **Code** mode and run:

```
{platform="docker"}
```

Logs from every container on the Docker host appear, along with a log volume
chart. Alloy labels each stream with `platform="docker"` and a `container`
label, so you can narrow the query to one container, for example
`{container="loki-grafana-logging-loki-1"}`.

![Log volume over time in Grafana Explore](docs/grafana-volume.png)

![Container logs collected by Alloy in Grafana Explore](docs/grafana-logs.png)

To stop everything:

```bash
docker compose down
```

## How it works

- `docker-compose.yml` defines the three services. Loki and Grafana data live
  in named Docker volumes, so logs survive restarts.
- `alloy/config.alloy` discovers containers through the Docker socket, labels
  each log stream with the container name, and pushes it to Loki.
- `grafana/provisioning/datasources/loki.yml` registers Loki as the default
  Grafana data source at startup, so there is no manual setup.

## Limitations

- Grafana runs with anonymous admin access so the demo opens without a login.
  This is for local use only; a real deployment would enable authentication.
- Alloy mounts the Docker socket read-only. That is needed to read container
  logs, but it is sensitive access and a production setup would restrict it.
- Loki uses its default single-instance configuration with local filesystem
  storage, which suits a demo but not production scale.