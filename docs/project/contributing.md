# Contributing to Beacon

Thank you for your interest in contributing. This page is the shared workflow for every Beacon
repository:

- [beacon-docs](https://github.com/MeshCore-Beacon/beacon-docs), this repo: deployment,
  configuration and operator documentation.
- [beacon-server](https://github.com/MeshCore-Beacon/beacon-server): the API and ingest. Its own
  [CONTRIBUTING.md](https://github.com/MeshCore-Beacon/beacon-server/blob/main/CONTRIBUTING.md)
  covers Go style, tests, database and API changes.
- [beacon-web](https://github.com/MeshCore-Beacon/beacon-web): the frontend. Its own
  [CONTRIBUTING.md](https://github.com/MeshCore-Beacon/beacon-web/blob/main/CONTRIBUTING.md)
  covers TypeScript style, tests and the feature layout.
- [beacon-flutter-app](https://github.com/MeshCore-Beacon/beacon-flutter-app): BEACON Mobile, the
  iOS and Android app. Its own
  [CONTRIBUTING.md](https://github.com/MeshCore-Beacon/beacon-flutter-app/blob/main/CONTRIBUTING.md)
  covers Dart style, tests and app releases.
- [beacon-push](https://github.com/MeshCore-Beacon/beacon-push): the push server that forwards
  alerts to the app. Its own
  [CONTRIBUTING.md](https://github.com/MeshCore-Beacon/beacon-push/blob/main/CONTRIBUTING.md)
  covers what the relay may and may not do.

Please read this before opening a PR anywhere.

## Before you start

**Talk first for anything bigger than a small fix.** On the code repos, open or comment on an
issue before starting work, so maintainers can say if something is already in progress or out of
scope. Issues are disabled on beacon-docs; for a docs restructure, a new
deployment type or a correction you are unsure about, reach out on the
[MeshCore Canada Discord](https://discord.gg/Gz3KvJx2hf). For typos, broken links and small
clarifications, just open a PR.

**One thing per PR.** Each pull request covers one logical change: a bug fix, a new endpoint, a
corrected variable table. PRs that touch many unrelated things are hard to review and hard to
revert.

**No fully AI-generated contributions.** We welcome contributors who use AI tools to assist
their work, but a PR should reflect the author's own understanding and judgement. PRs that
appear to be unreviewed AI output may be closed without further comment.

## Branches

Every Beacon repo, docs included, has the same two branches:

- `dev` is where all work lands. Contributors open pull requests against `dev`; maintainers
  commit to it directly.
- `main` holds releases only and is protected. It changes one way: a release pull request from
  `dev` into `main`, merged as a merge commit by a maintainer. A check in every repo
  (`main-source-guard.yml`) fails any pull request into `main` that does not come from that
  repo's own `dev` branch, so never target `main` with a change.

In beacon-docs, `main` describes the current release and `dev` describes what is coming next.
The release steps are in [Releases and versioning](../reference/releases.md).

## Workflow

1. Fork the repo and create a branch from `dev`.
2. Make your change.
3. Run that repo's checks (the table below).
4. Open a pull request against `dev` with a clear description of what changed and why,
   referencing any related issue.

## Checks before you open a pull request

CI runs these on every pull request. Run them first; each repo's own CONTRIBUTING explains them.

| Repo | Run |
|---|---|
| beacon-server | `go build ./...`, `gofmt -l .` (must print nothing), `go vet ./...`, `go test ./...`, `govulncheck ./...`. After changing SQL under `db/`, `sqlc generate`. After changing a handler or an API type, `swag init -g cmd/beacon/main.go -o docs --parseInternal --parseDependency`; CI fails when the committed Swagger is out of date. |
| beacon-web | `npm run build` (the only real typecheck), `npm run lint`, `npm test` |
| beacon-flutter-app | `dart format --set-exit-if-changed .`, `flutter analyze`, `flutter test` |
| beacon-push | `go build ./...`, `gofmt -l .` (must print nothing), `go vet ./...`, `go test -race ./...` |
| beacon-docs | `uv run zensical build --clean --strict` (must report no issues) and the [docs checklist](#checklist-before-opening-a-docs-pr) below |

beacon-server's CI also runs a selected set of integration tests and query plan checks against
PostgreSQL 16, which a plain `go test ./...` skips. If your change touches SQL, read the server's
CONTRIBUTING for how to run them locally, and watch CI on your pull request.

## Running the full stack locally

Most changes to a client or to the server are easier to check against the other running next to
it.

**beacon-server**, with a throwaway PostgreSQL in Docker:

```bash
git clone https://github.com/MeshCore-Beacon/beacon-server.git && cd beacon-server
cp env.example .env
cp config.yaml.example config.yaml
docker run -d --name beacon-postgres -p 5432:5432 \
  -e POSTGRES_USER=beacon -e POSTGRES_PASSWORD=beacon -e POSTGRES_DB=beacon postgres:16-alpine
go run ./cmd/beacon
```

Set `POSTGRES_DSN` and your broker credentials in `.env` (every variable is described in
[config.yaml](../reference/server/config-file.md)). Migrations run on startup. The API is on
`http://localhost:8080` and Swagger at `http://localhost:8080/swagger/index.html`.

**beacon-web**, in a second terminal:

```bash
git clone https://github.com/MeshCore-Beacon/beacon-web.git && cd beacon-web
npm install
cp .env.example .env.local
npm run dev
```

In `.env.local`, uncomment and set:

```
VITE_DEV_PROXY=http://localhost:8080
VITE_API_BASE=/api/v1
VITE_WS_URL=ws://localhost:5173/ws
```

Vite then proxies `/api` and `/ws` to the server and presents the server's own origin on the
WebSocket, so beacon-server's same-origin rule is satisfied without touching its config. If
you would rather have the browser talk to `localhost:8080` directly, add
`websocket: {allowed_origins: [http://localhost:5173]}` to the server's `config.yaml` instead.
Open `http://localhost:5173`.

**beacon-flutter-app**, against the same server:

```bash
git clone https://github.com/MeshCore-Beacon/beacon-flutter-app.git && cd beacon-flutter-app
flutter pub get
flutter run
```

The app has no built-in server. On first launch tap **Add server** and enter the address of
your local beacon-server as the device sees it: your computer's LAN address (for example
`http://192.168.1.20:8080`) on a phone, or `http://10.0.2.2:8080` on the Android emulator, where
`localhost` is the emulator itself.

## Checklist before opening a docs PR

- **Docs match reality.** If you change a variable, path, command or image name, check it
  against the actual files in `docker-deployment-*/` and `config-examples/`, and against the code
  in beacon-server or beacon-web when the behaviour lives there.
- **The site builds.** `uv run zensical build --clean --strict` reports no issues, and anchors match a
  heading. Preview your change with `uv run zensical serve` at
  `http://localhost:8000/`.
- **Compose still parses.** If you touched a `docker-compose.yml`:
    ```bash
    docker compose -f docker-deployment-type1/docker-compose.yml config
    ```
- **No secrets.** Never commit a real `.env`, real passwords, channel keys or MQTT credentials.
  Use placeholders like `CHANGE_ME` in examples.
- **No em dashes.** Use a comma, a period or a new sentence.

## Documentation style

- In the admin guide, write for an operator deploying Beacon for the first time. Assume Docker
  knowledge, not knowledge of this project. In the user guide, assume neither, and use the names
  shown in the app.
- Lead with the action. "Set `DOMAIN` to your public hostname", not "the `DOMAIN` variable
  should be configured".
- Say why only where the why prevents a mistake.
- Prefer concrete, copy-pasteable commands over prose, in fenced blocks with a language tag.
- One page, one job. Headings are things a reader searches for, not categories.
- Keep tables in step with the example config files; when a key changes, update
  `config-examples/config.yaml.example` and the page that describes it in the same PR.
- Documentation lives in `docs/` and is listed in `nav` in `zensical.toml`. Do not add
  READMEs in other folders.
- Put a page where its reader looks: `docs/user/` for people who use Beacon or own an observer,
  `docs/admin/` for people who run a server, `docs/reference/` for the API and design, and
  `docs/project/` for contributors. If a feature concerns both users and admins, give each its own
  page. The app stores link to the files in `docs/mobile/`, so never move them.
- [Take screenshots](screenshots.md) from the demo instance in `demo/`, never from a live server: real ones show
  people's names, messages and locations.
- In the user guide, begin each page with what it is good for, in words a newcomer knows. Put special cases
  in questions that open on a click, and explain new words in `docs/user/words.md`.
- Show both the browser and the phone version of a screenshot, as on the existing pages in the user guide.
- Use relative links between pages. To show a file from outside `docs/`, embed it on
  [Example files](../reference/server/example-files.md) and link there.
- When you move, rename or remove a page, you must add a redirect from its old path to `redirect_maps` in
  `zensical.toml`. The check on pull requests fails without it.
- When a code block is part of a file, show the file name with `title="data/app/config.yaml"` after the
  language.
- Abbreviations explained on every page are in `docs/includes/abbreviations.md`.
- Put a blank line before a list. Indent nested lists, and code blocks inside lists, by four
  spaces.

## Adding or changing a deployment

The deployment folders are meant to be copied to a server and run as-is. When editing one:

- Keep the folder self-contained: `docker-compose.yml`, the `data/` tree, and a `.env` the
  user creates from `config-examples/.env.example`.
- Every variable a user must set appears in `config-examples/.env.example` (for `.env`) or
  `config-examples/config.yaml.example` (for app config), and in [config.yaml](../reference/server/config-file.md).
- Keep service names and Caddyfile upstreams consistent; the proxy must resolve the names it
  proxies to.
- A new deployment type gets its own `docker-deployment-typeN/` folder, Caddyfile templates
  under `config-examples/caddy/`, and a page in `docs/`.

## Commit messages

Conventional commits, imperative, one line under 72 characters, with an optional scope:

```
docs(readme): clarify VITE_MAP_CENTER fallback behaviour
docs(deploy): add type 2 split server and web compose files
feat(routes): add observation_count to known routes response
fix(ingest): correct lat/lon divisor for advert payloads
chore: update logos
```

## More for developers

- beacon-server: [historical stats](https://github.com/MeshCore-Beacon/beacon-server/blob/main/docs/historical-stats.md),
  how the hourly rollups work.
- beacon-web: [translations](https://github.com/MeshCore-Beacon/beacon-web/blob/main/docs/translations.md),
  adding a language.

## Releases

Versioning, image tags and the release flow are in
[Releases and versioning](../reference/releases.md).

## Repo structure

```
docker-deployment-type1/   all-in-one Docker Compose deployment
docker-deployment-type2/   split server and web deployment
config-examples/           example .env and config.yaml, proxy configs (Caddy, nginx, Apache), fail2ban,
                           and the project's own push relay
docs/                      the documentation site
zensical.toml              site configuration and navigation
demo/                      demo instance with an invented network, for screenshots
logos/                     brand assets
AGENTS.md                  instructions for AI agents
```

## Recognition

If you would like to be listed as a contributor, add yourself to
[Contributors](contributors.md) in your PR.
