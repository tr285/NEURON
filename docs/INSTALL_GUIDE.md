# NEURON Installation Guide (macOS Apple Silicon)

## System Requirements
- **OS**: macOS 13 (Ventura) or newer
- **Architecture**: Apple Silicon (`arm64` / `aarch64` — M1, M2, M3, M4)
- **Disk Space**: ~500 MB free (including local SQLite database & per-user profiles)

## Installing from DMG
1. Download `NEURON_0.1.0_aarch64.dmg` (or latest release DMG).
2. Verify the SHA-256 checksum:
   ```bash
   shasum -a 256 NEURON_0.1.0_aarch64.dmg
   ```
3. Open the `.dmg` and drag **NEURON.app** into `/Applications`.

## First Launch (Unsigned Build Note)
Current local/CI builds are **unsigned** (`0 valid identities found` for Apple Developer ID on the build host).
If macOS Gatekeeper blocks launch:
1. Open `/Applications` in Finder.
2. Right-click (or Control-click) **NEURON.app** and choose **Open**.
3. Click **Open** in the confirmation dialog.

## Port & Process Behavior
- The desktop app automatically launches the bundled `neuron-backend` sidecar on `127.0.0.1:8765`.
- On quit, NEURON terminates its managed backend process and frees port `8765`.
