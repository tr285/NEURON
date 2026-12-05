# NEURON Recovery & Troubleshooting Guide

## Port 8765 Already in Use
If a stale backend process is holding port `8765`, run:
```bash
./scripts/stop.sh
lsof -nP -iTCP:8765 -sTCP:LISTEN
```

## Database Backup & Restore
NEURON uses SQLite WAL mode in `data/neuron.db` and per-user `data/profiles/<user_id>/neuron_profile.db`.
Back up safely using SQLite's online backup API (`sqlite3 data/neuron.db ".backup 'backup.db'"`) rather than copying raw `-wal` files mid-write.

## Super Admin Recovery
If you lose your `owner` password and SMTP is not configured, reset access directly via an authenticated SQLite maintenance script or `AuthService.confirm_password_reset` after generating a local reset token; never delete `data/neuron.db`.
