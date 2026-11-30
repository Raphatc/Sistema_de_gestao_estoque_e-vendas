# Project Memory

- Correct client repository: `Raphatc/Sistema_de_gestao_estoque_e-vendas`, base `de5bad1`.
- Purpose: private stock, sales and cash management for Green Tabacaria.
- Stack: Java 21, Spring Boot 4.1.0, MySQL; Next.js 16.2.9, React 19.2.4.
- Preserve original frontend pages, components and CSS. Only opt-in static deployment and same-origin API configuration were added.
- Canonical operations: `docs/HOMELAB.md`; runtime: `compose.homelab.yaml`.
- User explicitly authorized a fresh empty database on 2026-11-30.
- Prepare isolated `greentabacaria` stack, validate on private port 4180, then replace the wrong app on existing private port 4175. Preserve old app volumes and all TSF services.
- HTTP Basic and BCrypt remain the original authentication mechanism. Primary admin required; additional original accounts optional. Secrets generated outside Git, never store them here.
- Maven package, three focused security tests and static Next build passed. Existing lint has root/package resolution failure. Original context tests need database setup.
- GitHub access currently READ; never claim upstream push succeeded.
