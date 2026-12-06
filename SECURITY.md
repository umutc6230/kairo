# Security Policy

## Supported Versions

Security fixes are applied to the latest `main` branch and the current portable release.

| Version | Supported |
| :--- | :--- |
| `main` / latest release | Yes |
| Older builds | No |

## Security Architecture

- Kairo binds to `127.0.0.1` only and enforces `Host` / `Origin` checks plus a session token (`X-YAS-Oturum`).
- Provider API keys and stored secrets are encrypted at rest with Windows DPAPI under `data/` and masked in logs and UI.
- File and command tools are gated by `PolitikaMotoru` with canonical path validation and optional Windows AppContainer or container isolation.

## Reporting a Vulnerability

If you discover a security vulnerability, please do not open a public issue with exploit details.

Instead, report it privately via GitHub Security Advisories on this repository (`https://github.com/umutc6230/kairo/security/advisories/new`) or contact the product owner directly. Include reproduction steps, affected files/versions, and potential impact.
