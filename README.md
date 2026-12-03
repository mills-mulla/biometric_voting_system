# BVS — Biometric Voting System

A secure, transparent, biometric-verified election platform for organisations — companies, schools, unions, and civic bodies. One deployment per organisation. Every action is audit-logged with a SHA-256 hash chain that anyone can verify.

---

## Status

> Active development — not yet production-ready.

---

## Features

- **Biometric authentication** — server-side face recognition (DeepFace/Facenet) with active liveness detection; device fingerprint via WebAuthn (Touch ID, Android fingerprint — no raw data leaves the device)
- **Election state machine** — `Draft → Registration Open → Registration Closed → Voting Open → Voting Closed → Results Published → Archived`. No step can be skipped or reversed
- **Two-phase results** — vote counts are hidden from everyone (including admins) until the Election Admin explicitly publishes results
- **Append-only audit log** — every action writes a SHA-256 hash-chained entry. A PostgreSQL trigger blocks UPDATE and DELETE at the database level. Anyone can hit `/audit/verify/` to check chain integrity
- **Officer approval workflow** — voters self-register, an Election Officer reviews and approves/rejects each registration before voting opens
- **Biometric deduplication** — new face descriptors are compared against all existing voters at registration time to prevent double-registration
- **Vote receipts** — each voter receives an opaque receipt code per position that proves they voted without revealing who they voted for
- **Role-based access** — SuperAdmin, ElectionAdmin, ElectionOfficer, Voter, Observer

---

## Architecture

```
bvs/
  core/        Organization, AuditLog (hash chain, append-only trigger)
  accounts/    Custom User, roles, login/logout/register
  elections/   Election state machine, Position, Candidate
  voters/      VoterRoll, VoterRollEntry, officer approval queue
  biometrics/  FaceTemplate (encrypted), FingerprintCredential, LivenessChallenge
  voting/      Vote (immutable), cast flow, receipt, two-phase results
  audit/       Public log viewer, chain verification endpoint
  api/         DRF endpoints — face enroll/verify, WebAuthn fingerprint, liveness
```

**Stack:** Django 5 · PostgreSQL 18 · Redis · Celery · DeepFace · WebAuthn · Docker Compose

---

## Quick Start

### Prerequisites

- Docker and Docker Compose
- A camera-equipped device for biometric enrollment

### 1. Clone and configure

```bash
git clone <repo-url>
cd biometric_voting_system
cp .env.example .env
```

Edit `.env` and set at minimum:

```env
SECRET_KEY=<generate a long random string>
DB_PASSWORD=<strong password>
BIOMETRIC_ENCRYPTION_KEY=<generate with command below>
```

Generate the biometric encryption key:

```bash
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### 2. Build and start

```bash
docker compose up --build
```

This starts four services: `web` (Django + Gunicorn), `db` (PostgreSQL 16), `redis`, `celery` (biometric dedup worker).

Migrations run automatically on startup.

### 3. Create the first admin

```bash
docker compose exec web python manage.py createsuperuser
```

Then log in at `http://localhost:8000/admin/` and set the user's role to `super_admin` or `election_admin`.

---

## Running an Election — Step by Step

### As Election Admin

1. Log in → you are redirected to the Elections dashboard
2. **Create election** — give it a title and description
3. **Add positions** — President, Secretary, etc. (only possible in Draft)
4. **Add candidates** to each position (only possible in Draft)
5. **Advance to Registration Open** — voters can now register
6. **Advance to Registration Closed** — no new registrations
7. **Advance to Voting Open** — approved voters can now cast ballots
8. **Advance to Voting Closed** — no more votes accepted
9. **Advance to Results Published** — results become publicly visible

### As Election Officer

1. Log in → redirected to the Approval Queue
2. Review pending voter registrations — approve or reject with a reason
3. Approved voters can vote once the election moves to Voting Open

### As Voter

1. Register an account at `/accounts/register/` — includes face enrollment with liveness check
2. Log in
3. Find an open election and click **Register to Vote**
4. Wait for officer approval
5. Once approved and voting opens, click **Cast Your Vote**
6. Select one candidate per position, review your ballot, confirm
7. Save your receipt codes

---

## Audit Log

The audit log is publicly readable at `/audit/`. No login required.

To verify chain integrity:

```bash
curl http://localhost:8000/audit/verify/
```

Response:

```json
{
  "ok": true,
  "entries_checked": 1042,
  "broken_at": null,
  "message": "Chain intact."
}
```

If `ok` is `false`, `broken_at` contains the UUID of the first broken entry.

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `SECRET_KEY` | ✅ | Django secret key — long random string |
| `DEBUG` | | `True` for development, `False` for production |
| `ALLOWED_HOSTS` | ✅ | Comma-separated hostnames |
| `DB_NAME` | ✅ | PostgreSQL database name |
| `DB_USER` | ✅ | PostgreSQL user |
| `DB_PASSWORD` | ✅ | PostgreSQL password |
| `DB_HOST` | | Default: `db` (Docker service name) |
| `DB_PORT` | | Default: `5432` |
| `BIOMETRIC_ENCRYPTION_KEY` | ✅ | Fernet key for encrypting face descriptors at rest |
| `REDIS_URL` | | Default: `redis://redis:6379/0` |
| `ORG_NAME` | | Displayed in the UI |

---

## Security Notes

- Face descriptors are encrypted at rest using Fernet symmetric encryption
- The `BIOMETRIC_ENCRYPTION_KEY` must be kept secret — losing it means biometric data cannot be decrypted
- SSL certs are **not** committed to the repository — use a reverse proxy (nginx + Let's Encrypt) in production
- The audit log append-only trigger fires at the PostgreSQL level — application-level bypasses cannot defeat it
- WebAuthn fingerprint credentials never transmit raw fingerprint data — only a cryptographic assertion

---

## Development

```bash
# Run without Docker (requires local PostgreSQL and Redis)
cd bvs
pip install -r requirements.txt
export $(cat ../.env | xargs)
python manage.py migrate
python manage.py runserver
```

Run Celery worker separately:

```bash
celery -A bvs worker -l info -Q biometrics,default
```

---

## Threat Model

See [SECURITY.md](SECURITY.md) for the full threat model covering identity fraud, double voting, result manipulation, insider threats, and infrastructure attacks, along with the countermeasure for each.

---

## Roadmap

- [ ] Email notifications (registration approved, voting open)
- [ ] CSV voter roll import for bulk registration
- [ ] Celery-based async biometric deduplication at scale
- [ ] S3/MinIO audit log export on archive
- [ ] Multi-language support

---

## License

MIT — see [LICENSE](LICENSE)
