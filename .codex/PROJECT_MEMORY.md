# Project Memory

- Correct client repository: `Raphatc/Sistema_de_gestao_estoque_e-vendas`, base `de5bad1`.
- Purpose: private stock, sales and cash management for Green Tabacaria.
- Stack: Java 21, Spring Boot 4.1.0, MySQL; Next.js 16.2.9, React 19.2.4.
- Preserve original frontend pages, components and CSS. Only opt-in static deployment and same-origin API configuration were added.
- Canonical operations: `docs/HOMELAB.md`; runtime: `compose.homelab.yaml`.
- User explicitly authorized a fresh empty database on 2026-11-30.
- Deployed isolated `greentabacaria` stack after staging validation on port 4180. Production uses private port 4175 and https://greentabacaria.com.br (plus www). Portainer environment 3, managed stack 13. Old wrong-app frontend stopped; old volumes and TSF preserved.
- HTTP Basic and BCrypt remain the original authentication mechanism. Primary admin required; additional original accounts optional. Secrets generated outside Git, never store them here.
- Maven package, six focused security/cash tests and static Next build passed. Real MySQL smoke passed product CRUD, stock, cash/credit payment and reversals at debt 0/10/100, then removed its temporary records. Public login and original screens verified. Existing lint has root/package resolution failure. Original context tests need database setup.
- Cash fix records actual debt reduction internally per sale; reversal restores only that amount. Sale/stock/cash mutations are transactional. V001 manual additive migration applied after protected backup. Legacy paid sales without debt-effect history reject reversal with HTTP 409; never guess historical amounts.
- Runtime images: greentab-backend:4dff149f2321 and greentab-frontend:4dff149f2321. Store delivered empty, cash zero. Secret files remain outside Git and protected in server and Portainer volumes.
- GitHub account GuilhermeGms3 now has WRITE (2026-11-30); original deployment and cash fix commits pushed to origin/main.
- Automatic deployment: .github/workflows/homelab.yml tests Maven with isolated MySQL, tests Python deployment safety, builds Next static, publishes public runtime release homelab-<full main SHA> without secrets. User systemd timer polls every five minutes; no incoming SSH or GitHub server secrets. Canonical operating instructions: docs/HOMELAB.md.
- Poller/Compose are operator-installed and do not self-update from release artifacts. Only backend/frontend change; backup before update, image rollback plus authenticated smoke on failure. Production image aliases stay stable for Portainer; immutable SHA tags retain revision history. Failed revisions require --retry or a newer commit.
- Latency probe runs as a separate user timer. It logs local proxy and authenticated inventory timings with VM pressure in the systemd journal. See `docs/HOMELAB.md`.
- Os picos de 30/12/2026 coincidiram com RAM superalocada no Proxmox e swap no mesmo disco das VMs. Foram gravados 5.120 MiB para a Pipeline e 1.536 MiB para a Edge Proxy, com devolução de memória em execução e memória base pendente para a próxima partida. O guia de operação registra como conferir a convergência.
