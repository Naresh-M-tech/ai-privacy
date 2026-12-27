# Security Limitations & Ethical Guarantees

- **No HTTPS decryption:** `PrivacyVpnService` inspects IP header metadata only (destination IP, protocol, packet length). Encrypted TLS/HTTPS payloads are never decrypted or read.
- **No root or security bypasses:** Operates strictly within standard Android APIs (`PackageManager`, `AppOpsManager`, `UsageStatsManager`, `VpnService`).
- **Permissions ≠ proof of collection:** Requested/granted permissions indicate technical capability, not proven data exfiltration.
- **Missing disclosures ≠ malice:** Apps without an analyzed privacy policy receive lower `evidence_coverage` instead of malicious risk penalties.
- **Unknown attribution labeled honestly:** Network connections without reliable UID/package attribution are recorded as `unknown`.
- **Policy crawling ethics:** The research pipeline respects timeouts, rate limits, and never bypasses authentication or anti-bot protections.
- **Demo dataset disclosure:** Entries seeded by `app/database/seed.py` are clearly suffixed `(Demo)` for local evaluation.
