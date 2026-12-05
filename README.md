# Login Monitor: One Service, Four Ways

**Course:** CET322 Introduction to Cloud Computing, Faculty of Engineering Technology, El Sewedy University of Technology
**Track:** D (Cybersecurity)
**Academic year:** 2026/2027

A small web service that records every login attempt made against our own application and flags accounts with repeated failed logins, so an administrator can see when someone is trying to guess a password. The same service is deployed in four ways (virtual machine, containers, Kubernetes, hybrid) and the four deployments are compared using measurements taken by the team.

> The application is the means of the project, not its purpose. It is kept deliberately small so that the effort goes into deployment, operation and measurement.

---

## 1. Team

| # | Name |
|---|------|
| 1 | Omar Rady |
| 2 | Yussuf Amr |
| 3 | Mohamed Hany |
| 4 | Mohamed Abdelrazek |
| 5 | Mohamed Hatem |
| 6 | Anwer Nasr |
| 7 | Abdelrahman Saned |

Individual contributions are listed in the contribution statement (D7).

---

## 2. Problem and Users

**Problem.** A login page is a common target for password guessing. Without a record of attempts, nobody notices repeated failures against the same account.

**Users.**
- **End user:** signs in through the login page.
- **Administrator:** opens the admin page to review recent attempts and see which accounts look suspicious.

**Smallest useful version.** One login page that records each attempt, and one admin page that lists recent attempts and flags any account whose last five attempts all failed.

---

## 3. Goals and Non-Goals

### Goals
- Record every login attempt (username, success or failure, timestamp).
- Flag any account with 5 consecutive failed attempts.
- Run the same two-component service as a VM, as containers, on Kubernetes, and as a hybrid.
- Keep data across restarts and Pod or container deletion.
- Measure and compare the four deployments.

### Non-Goals
- Real authentication, user registration or password storage.
- Blocking or rate limiting attackers (the service only observes and flags).
- Extra application features (they carry no marks in this project).

---

## 4. Architecture

The service has two components that communicate:

1. **Web application** (Python, Flask) on port 8000.
2. **Database** (PostgreSQL 16) on port 5432.

```mermaid
flowchart LR
    U[User / Admin browser] -->|HTTP :8000| A[Web app<br/>Flask]
    A -->|SQL :5432| D[(PostgreSQL<br/>attempts table)]
    D --- V[(Volume: pgdata)]
```

### Request flow

1. The browser sends `POST /` with a username and password.
2. The app checks the demo credentials, then inserts one row into `attempts` (username, success, time).
3. The admin opens `GET /admin`. The app runs one query to find flagged accounts and one query for the latest 50 attempts, then renders both.

---

## 5. Components

### 5.1 Web application (`app.py`)

| Route | Method | Purpose |
|-------|--------|---------|
| `/` | GET | Show the login form |
| `/` | POST | Record the attempt and show the result message |
| `/admin` | GET | Show flagged accounts and the latest 50 attempts |

- The app reads its database settings from environment variables, so the same code runs unchanged in every deployment model.
- At start-up the app retries the database connection (20 tries, 2 seconds apart) and creates the table if it does not exist. This removes any dependency on start order.
- Only demo credentials are used (`demo` / `demo123`). No real passwords or keys are stored in the repository.

| Variable | Default | Meaning |
|----------|---------|---------|
| `DB_HOST` | `db` | Database host name or IP address |
| `DB_NAME` | `loginmonitor` | Database name |
| `DB_USER` | `postgres` | Database user |
| `DB_PASSWORD` | `postgres` | Database password (course demo value only) |

### 5.2 Database (PostgreSQL 16)

Single table:

```sql
CREATE TABLE IF NOT EXISTS attempts (
    id        SERIAL PRIMARY KEY,
    username  TEXT,
    success   BOOLEAN,
    at        TIMESTAMP DEFAULT NOW()
);
```

### 5.3 Flagging rule

An account is flagged as suspicious when its **five most recent attempts are all failures**. The query numbers each account's attempts from newest to oldest, keeps the first five, and flags the account if it has exactly five and none of them succeeded.

An empty username is treated as an account name like any other, so repeated empty submissions are also flagged.

---

## 6. Deployment Models

The same service is deployed four ways.

| Stage | Week | Model | What it shows |
|-------|------|-------|---------------|
| 1 | 10 | Virtual machine | Ubuntu on VirtualBox, app served through Nginx, installation steps written down |
| 2 | 10 | Containers | Dockerfile, two containers on one network, data in a volume |
| 3 | 11 | Kubernetes | minikube, Deployment with two replicas, Service, self-healing, scaling |
| 4 | 12 | Hybrid | Database on the VM, application in containers on Kubernetes |

### Stage 2: Containers (completed)

#### Design

```mermaid
flowchart TB
    subgraph H[Docker host]
        subgraph N[Docker network: loginnet]
            A[container: app<br/>image login-monitor<br/>port 8000]
            D[container: db<br/>image postgres:16]
        end
        V[(volume: pgdata)]
        D --- V
    end
    B[Browser] -->|localhost:8000| A
    A -->|host name db :5432| D
```

| Decision | Reason |
|----------|--------|
| Separate database container | Two components that communicate, as required |
| User-defined network `loginnet` | Containers find each other by name, so the app connects to the host name `db` |
| Named volume `pgdata` | Data lives outside the container, so it survives restart and removal |
| Only the app publishes a port | The database is reachable only from inside the network |
| `python:3.12-slim` base image | Small image and fast build |

#### Files

| File | Purpose |
|------|---------|
| `app.py` | The Flask application |
| `requirements.txt` | Python dependencies (`flask`, `psycopg2-binary`) |
| `Dockerfile` | Builds the application image |

#### Run it

```bash
# 1. Network and volume
docker network create loginnet
docker volume create pgdata

# 2. Database container
docker run -d --name db --network loginnet \
  -v pgdata:/var/lib/postgresql/data \
  -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=loginmonitor \
  postgres:16

# 3. Build the application image
docker build -t login-monitor .

# 4. Application container
docker run -d --name app --network loginnet -p 8000:8000 login-monitor
```

Open `http://localhost:8000`. The admin page is at `http://localhost:8000/admin`.

#### Verify

1. Submit a wrong username five times in a row (for example `test`).
2. Open `/admin`. The account appears under **Suspicious accounts**.
3. Restart the containers:
   ```bash
   docker restart db
   sleep 5
   docker restart app
   ```
4. Open `/admin` again. The attempts are still listed.
5. Stronger test: remove and recreate both containers.
   ```bash
   docker rm -f db app
   docker run -d --name db --network loginnet -v pgdata:/var/lib/postgresql/data \
     -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=loginmonitor postgres:16
   sleep 10
   docker run -d --name app --network loginnet -p 8000:8000 login-monitor
   ```
   The data is still present, because it lives in the `pgdata` volume and not in the container.

#### Clean up

```bash
docker rm -f app db
docker network rm loginnet
docker volume rm pgdata     # this deletes the stored data
```

### Stage 1: Virtual machine (in progress)

Planned: Ubuntu Server on VirtualBox, the app installed on the VM and served through Nginx so it opens in the host browser, the database on the same VM or on a second one. Installation steps will be added to `docs/vm-install.md`.

### Stage 3: Kubernetes (planned)

Planned: minikube cluster, Deployment with two replicas and a Service, a deleted Pod is replaced, scaling from two to four replicas with one command. The YAML files will be kept in `k8s/`.

### Stage 4: Hybrid (planned)

Planned design:

```mermaid
flowchart LR
    B[Browser] --> S[Kubernetes Service]
    subgraph K[Kubernetes cluster: minikube]
        S --> P1[Pod: app]
        S --> P2[Pod: app]
    end
    P1 -->|VM IP :5432| DB[(PostgreSQL on the VM)]
    P2 -->|VM IP :5432| DB
```

| Component | Placed on | Why |
|-----------|-----------|-----|
| Database | Virtual machine | Stateful and long-lived, so a dedicated machine suits it |
| Application | Containers on Kubernetes | Stateless, so it can be replicated, replaced and scaled |

The application image from Stage 2 is reused. The database address is passed through `DB_HOST`. The check is that data remains after the application Pods are deleted.

---

## 7. Failure Behaviour and Persistence

| Event | Result |
|-------|--------|
| App container restarts | Service returns, data intact |
| Database container restarts | App reconnects on the next request, data intact |
| Either container removed and recreated | Data intact, because it is stored in the `pgdata` volume |
| Volume removed | Data lost (expected) |
| App starts before the database is ready | App retries the connection for about 40 seconds |

---

## 8. Security Considerations

- The service is run only on machines owned and operated by the team. No scanning or attacking of other networks.
- Only synthetic data. No real personal records.
- The demo credentials and database password are placeholders for the course. They must not be reused anywhere else.
- Real passwords and keys are never committed to this repository.
- The service only records and flags. It does not block attackers.

---

## 9. Measurements (to be completed)

| Measure | VM | Containers | Kubernetes | Hybrid |
|---------|----|------------|------------|--------|
| Time to start the service | | | | |
| Disk space used | | | | |
| Memory used when idle | | | | |
| Behaviour when the application is stopped | | | | |
| Effort to run four copies of the application | | | | |

Useful commands for the container column: `docker images`, `docker stats --no-stream`, `docker system df`.

---

## 10. Repository Layout

```
login-monitor/
├── app.py
├── requirements.txt
├── Dockerfile
├── README.md
├── docs/            # VM installation steps, diagrams (planned)
└── k8s/             # Kubernetes YAML files (planned)
```

---

## 11. Timeline

| Week | Work | Checkpoint |
|------|------|------------|
| 9 | Team, track, proposal, repository | Proposal approved |
| 10 | Stage 1 (VM) and Stage 2 (containers) | Checkpoint 1 |
| 11 | Stage 3 (Kubernetes) | Checkpoint 2 |
| 12 | Stage 4 (hybrid), measurements | Checkpoint 3 |
| 13 | Report, README, backup video, demonstration | Deliverables submitted |
| 14 | Remaining demonstrations | |

---

## 12. Tools

VirtualBox with Ubuntu Server, Nginx, Docker, minikube and kubectl, PostgreSQL, Python and Flask, Git and GitHub, Visual Studio Code. All are free of charge.

---

## 13. Use of AI Tools

AI assistants were used to help write and debug code and configuration, in line with university policy. Every team member is expected to be able to explain the submitted work.
