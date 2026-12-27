# Digital License Management

Created by Devin B. Royal

Copyright © 2026 Devin B. Royal. All Rights Reserved.

## Proprietary source snapshot

This repository contains proprietary JAVA1KIND™ source code created by Devin B. Royal. Publication of this source does not grant a licence to use, copy, modify, distribute, or create derivative works, except where a separate licence file in this repository expressly grants those rights.

Repository visibility at publication: **public**.

### Included source components

- `.` — source component `portfolio-completion-20261211/MS10-DIGITAL-LICENSE-MANAGEMENT` (33 files)

Runtime state, credentials, private keys, environment files, dependency directories, databases, logs, backups, and generated build caches were excluded from this snapshot.

---

## Project README

<!-- Copyright © 2026 Devin B. Royal. All Rights Reserved. -->
# Digital License Management Platform
JAVA1KIND™ white-label micro-SaaS. **Product ID:** J1K-MS-DLM-010 | **Port:** 5110 | **Version:** 1.0.0

Local-first Flask + SQLite software-license tracker. Record licenses (vendor,
license key, perpetual/subscription type, seat count, Decimal cost, renewal
date), assign seats to people with the seat limit enforced, track vendors, and
schedule renewals. Dashboard shows license/seat/vendor counts, upcoming
renewals, total active cost, and licenses renewing within 90 days. First run
creates the admin account (password at least 8 characters). CSRF-protected
forms; binds 127.0.0.1 by default (set HOST to widen).

## Run (no Docker required)
```bash
./install.sh   # creates a venv under ~/.java1kind/J1K-MS-DLM-010 and installs requirements
./start.sh     # http://127.0.0.1:5110  (PORT / DATA_DIR / BRAND_NAME env overrides)
```
Docker is optional and never required; the plain Python path above is first-class.

## Honest limitations
Tracking only — no license-key validation/activation against vendors, no
automated discovery of installed software, and no email renewal reminders
(renewals are a dashboard list). License keys are stored as plain text in the
local SQLite database, so protect the data directory. No SSO/MFA.
White-label via BRAND_NAME.
<!-- Copyright © 2026 Devin B. Royal. All Rights Reserved. -->

---

Created by Devin B. Royal

Copyright © 2026 Devin B. Royal. All Rights Reserved.
