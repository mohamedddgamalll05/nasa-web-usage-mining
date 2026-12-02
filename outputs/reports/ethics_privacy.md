# Ethical & Privacy Analysis (BONUS 12)

## Concerns
- **User privacy:** Hostnames/IPs are pseudonymous identifiers.
- **Session tracking:** Heuristic sessionization can mis-attribute users behind NAT.
- **GDPR:** Modern reuse requires lawful basis, minimization, and erasure rights.
- **Security:** Raw logs must not be exposed in public dashboards.

## Mitigation Strategies
1. Hash identifiers at ingest; never display raw IPs to analysts without role access.
2. Publish only aggregated KPIs externally.
3. Document retention (e.g., 90-day rolling window).
4. Obtain consent for client-side tracking in production systems.
5. Audit recommendation models for segment bias (geography, bot contamination).

## Responsible AI
- Explain recommendations (Markov + rules + lift).
- Allow opt-out of personalization.
- Human review for high-stakes content changes.
