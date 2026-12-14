<div><h1 align="center">guardian</h1><p align="center">A self-hosted image proxy with referrer analytics and access control. One Python program: FastAPI serves the images, NiceGUI is the dashboard.</p></div>

### Features

- **Albums:** import images by URL, upload files, replace an image's file while keeping its link and stats, drag to reorder.
- **Local-first serving:** images are served from local disk when a copy exists, otherwise fetched from their source URL. "Pull" downloads an album's images to disk.
- **Referrer analytics:** views per image and per referring domain. Requests without a referrer are counted as `direct`.
- **Domain firewall:** ban, unban or forget domains, with an optional redirect image for banned referrers.

### Ports

| Port | Serves | Exposure |
|------|--------|----------|
| `8082` | `/assets/{id}.{ext}`, `/assets/{id}`, `/art/{id}`, `/health`, `/robots.txt` | public |
| `8083` | dashboard | private |

The dashboard has **no authentication**. Bind it to localhost (as `docker-compose.yml` does) and put it behind a reverse proxy that authenticates, e.g. Caddy with Authelia forward auth. Never expose it directly.

Image responses are sent with `no-store` so that bans and view counts apply to every request; don't add caching in front of the public port.

### Quick start

```bash
cp .example.env .env   # then edit it
docker compose up -d
```

To update:

```bash
docker compose pull && docker compose up -d
```

Public images on `http://localhost:8082`, dashboard on `http://127.0.0.1:8083`.

### Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PUBLIC_URL` | `http://localhost:8082` | Public base URL the dashboard uses to build image links |
| `TZ` | `UTC` | Timezone for the dates in the dashboard |
| `DATA_PATH` | `/app/data` | Data directory |
| `DB_PATH` | `/app/data/assets.db` | SQLite database path |

### Code

```
backend/       public server, database, images, referrers
pages/         one file per dashboard page
main.py        starts both
theme.py       dashboard colors and defaults
```

### Storage layout

```
data/
  assets.db*        live SQLite database (plus WAL files)
  images/{id}       local image copies, no extension
  backup/assets.db  database snapshot, refreshed hourly
```

### Backups (restic)

Back up `data/images` and `data/backup`. Exclude the live `data/assets.db*` files; copying them while the server runs can produce a corrupt backup. The snapshot in `data/backup/assets.db` is written with `VACUUM INTO` and swapped in atomically, so it is always consistent.

```bash
restic backup data/images data/backup
```

### Development

```bash
DATA_PATH=data DB_PATH=data/assets.db uv run main.py
```
