# Django + Vue SaaS Starter

[![CI](https://github.com/mortogo321/django-vuejs-saas/actions/workflows/ci.yml/badge.svg)](https://github.com/mortogo321/django-vuejs-saas/actions/workflows/ci.yml)
[![Python 3.15](https://img.shields.io/badge/python-3.15-blue.svg)](https://www.python.org/downloads/)
[![Django 6.1](https://img.shields.io/badge/django-6.1-092E20.svg)](https://www.djangoproject.com/)
[![Vue 3](https://img.shields.io/badge/vue-3-4FC08D.svg)](https://vuejs.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A starting point for a web app that teams use. People create an account, start a team, and invite
others with a link. The features that you add belong to a team, and only its members can reach them.

Built with Django REST framework, Vue and TypeScript, PostgreSQL and Redis. Payments and emails are
not included.

## Architecture

```mermaid
flowchart LR
    user([Browser]) -->|":8080"| nginx["nginx<br>page built with Vue"]
    nginx -->|"/api and /admin"| django["Django<br>API and admin pages"]
    django <-->|users and teams| db[("PostgreSQL")]
    django <-->|sessions and limits| redis[("Redis")]
```

- **One address:** the page and the API are the same website for the browser. So there is nothing to
  set up for CORS, and the login is a cookie that scripts cannot read.
- **Separate teams:** an endpoint of a team first checks that the user is a member. Everyone else
  gets a 404, the same as for a team that does not exist.
- **Closed by default:** a new endpoint needs a login, unless it says otherwise.

## Quick start

Needs Docker 25 or newer with Compose, and `make`.

```bash
make up      # build and start everything
```

Open http://localhost:8080, create an account, and then a team. To join it as a second person, open
the invite link in a private window.

`make admin` creates an account for the admin pages at http://localhost:8080/admin/. `make down`
stops everything and keeps the accounts and teams.

## Add your own feature

This endpoint lists the notes of a team. `Note` is a model with a foreign key to `Team`.

```python
class NotesView(TeamView):
    @extend_schema(responses=NoteSerializer(many=True))
    def get(self, request: Request, team_id: UUID) -> Response:
        """Lists the newest notes of the team."""
        notes = self.team.notes.order_by("-id")[:100]
        return Response(NoteSerializer(notes, many=True).data)
```

```python
# server/core/urls.py
path("api/teams/<uuid:team_id>/notes/", NotesView.as_view()),
```

`TeamView` checks the membership before `get` runs, and provides `self.team` and `self.membership`.
Use `self.membership.is_owner` for what only the owner may do. The tests try every endpoint in the
API documentation as a user of another team, so they also check the new one.

A new Django app also needs its name in `INSTALLED_APPS` in `server/core/settings.py`, and its
folder in `server/Dockerfile` and `server/.dockerignore`.

## API

Interactive documentation: http://localhost:8080/api/docs/

| Endpoint | What it does |
|---|---|
| `GET /api/session/` | Shows who is logged in, and sets the cookie with the CSRF token |
| `POST /api/session/` | Logs in with `username` and `password` |
| `DELETE /api/session/` | Logs out |
| `POST /api/users/` | Creates an account with `username` and `password`, and logs in |
| `GET /api/teams/` | Lists your teams. The first one is the active team. |
| `POST /api/teams/` | Creates a team with this `name`. You are its owner. |
| `POST /api/teams/join/` | Joins the team with this `invite_code` |
| `GET /api/teams/{id}/` | Shows the members, and to the owner also the invite code |
| `POST /api/teams/{id}/switch/` | Makes this the active team |
| `POST /api/teams/{id}/invite-code/` | Replaces the invite code. Only for the owner. |
| `DELETE /api/teams/{id}/members/{id}/` | Removes a member. The owner can remove all others, and members can only leave. |
| `GET /api/health/` | Shows that Django is running |

All methods other than `GET` need the CSRF token from the cookie `csrftoken` in the header
`X-CSRFToken`. Errors are JSON with a `detail` field:

| Status | Reason |
|---|---|
| 400 | The request is not valid. Instead of `detail`, there is a list of reasons for each field. |
| 403 | Not logged in, not allowed, a wrong password, or no CSRF token |
| 404 | You are not in this team, or there is nothing at this address |
| 429 | Too many new accounts from your address in the last minute |

## Settings

Lines in `.env` (see [.env.example](.env.example)), or environment variables. All of them are
optional, and an empty one counts as missing. The deploy job in
[ci.yml](.github/workflows/ci.yml) fills them from the variables and secrets of the GitHub
repository.

| Variable | Default | Meaning |
|---|---|---|
| `ALLOWED_HOSTS` | | Domains of a public site, separated by commas. `localhost` always works. |
| `DJANGO_SECRET_KEY` | a key that everybody knows | Protects the logins. A public site does not start without its own key, and a new key logs everybody out. |
| `USE_HTTPS` | `False` | `True` if a proxy in front of the site handles HTTPS |
| `POSTGRES_HOST`, `POSTGRES_PORT` | `localhost`, `5432` | Address of PostgreSQL. In Docker Compose, the default host is its own container, and the port is the one on your computer. |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | `saas` for each | Database and login. Docker Compose creates them when it first starts. |
| `REDIS_URL` | `redis://localhost:6379/0` | Address of Redis. In Docker Compose, the default is its own container. |
| `LOG_LEVEL` | `INFO` | How much Django writes to the log, for example `WARNING` |
| `DEBUG` | `False` | Error pages that show code and settings. Only `make backend` turns it on, and Docker Compose ignores it. |

## Putting it online

Docker Compose opens the ports on the computer itself only. For a public site, set these in `.env`,
with the output of `openssl rand -hex 32` as the key:

```bash
ALLOWED_HOSTS=example.com
DJANGO_SECRET_KEY=
USE_HTTPS=True
```

Then put a proxy for HTTPS in front of port 8080. For [Caddy](https://caddyserver.com/), this
`Caddyfile` is enough:

```
example.com {
    reverse_proxy localhost:8080
}
```

Any other proxy must keep the `Host` header, set `X-Forwarded-Proto`, add the address of the visitor
to `X-Forwarded-For`, and redirect HTTP to HTTPS. Caddy does all of this by itself.

With `USE_HTTPS`, browsers remember for a year to open the domain **and all its subdomains** with
HTTPS only.

## Good to know

- **Nothing sends emails.** If somebody forgets the password, an admin sets a new one in the admin
  pages, under Users.
- **Only an admin can delete a team or change its owner.** A new owner takes two steps, because a
  team never has two owners: make the old one a member and save, then choose the new one and save
  again.
- **There are limits.** A user can be in 20 teams, and a team can have 100 members
  (`server/teams/views.py`). In one minute, a user name gets 10 tries to log in, and an address gets
  60 tries (`server/accounts/backends.py`) and 10 new accounts (`server/accounts/views.py`).

## Development

Needs [uv](https://docs.astral.sh/uv/), [Bun](https://bun.sh/), Docker and `make`.

```bash
make setup       # install Python 3.15 and the dependencies
make backend     # Django on port 8000, restarts after a change
make frontend    # in a second terminal: the page on http://localhost:5173
make lint        # Ruff, Biome and vue-tsc
make test        # starts PostgreSQL and Redis
make smoke       # checks a stack started with make up
```

```
server/
  accounts/            Users, login, sign-up and the limits
  teams/               Teams, members and invite codes
  core/                Settings, routes and the health check
  smoke.py             Uses the running site like a browser
frontend/
  src/App.vue          Shows the login or the teams
  src/LoginForm.vue    Login and sign-up
  src/TeamPage.vue     Members, invite link, other teams
  src/api.ts           Requests to the API, and the types of its answers
  nginx.conf           Serves the page, and passes the rest on to Django
```

The tests use a real PostgreSQL and Redis, with a database and keys of their own. CI also builds the
images, starts them, and uses the site like two people who share a team.

TypeScript stays on version 6, because `vue-tsc` does not start with version 7.

## Upgrading from version 0.2

- **The database must be empty.** The users are in another table, and PostgreSQL 19 does not start
  with the files of version 17. `docker compose down --volumes` deletes the old database.
- Everything is at http://localhost:8080 instead of ports 8000 and 5173. The landing page of Django
  is gone.
- `Team` and `Membership` replace `Profile` and its `active_team_id`.
- `make up` replaces the Docker Compose files and the `.env` files of the environments. Change the
  settings in `.env`, or with GitHub variables.
- `DEBUG` is off by default. The settings `APP_ENV`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`,
  `SECURE_SSL_REDIRECT` and `VITE_API_URL` are gone.
- SQLite no longer works. `make backend` and `make test` start PostgreSQL.
- `requirements.txt` is gone. `uv.lock` has the exact version of every dependency.

## License

MIT, see [LICENSE](LICENSE).
