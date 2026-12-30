# Implantação Green Tabacaria

Fonte: `Raphatc/Sistema_de_gestao_estoque_e-vendas`, base `de5bad1`.
As páginas e componentes visuais permanecem originais. O modo de exportação
estática é opt-in (`STATIC_EXPORT=true`), e `NEXT_PUBLIC_API_URL=same-origin`
conecta o front à API do mesmo domínio. O padrão Render continua disponível
para os ambientes antigos. O Nginx encaminha `/api/` ao Spring Boot.

## Build fora do servidor

1. No frontend: `npm ci`; configurar `STATIC_EXPORT=true`,
   `NEXT_PUBLIC_API_URL=same-origin` e executar `npm run build`.
2. No backend: `./mvnw -Dtest=SecurityConfigTest,CaixaServiceTest test` e
   `./mvnw -DskipTests package`, com Java 21.
3. Os Dockerfiles em `deploy/` recebem o JAR e `frontend/out` prontos. Isso evita
   compilar Java/Next dentro do homelab. Os arquivos `.dockerignore` de cada
   Dockerfile limitam o contexto aos artefatos necessários, sem `.env`.

## Runtime

`compose.homelab.yaml` cria a stack independente `greentabacaria`, com Nginx,
Spring Boot e MySQL 8.4. O banco não publica portas; a API só fica acessível
pelo proxy. Limites iniciais: frontend 64 MiB, backend 640 MiB e MySQL 512 MiB.
O Java tem heap máximo de 256 MiB. O MySQL usa buffer pool de 64 MiB e até
25 conexões. Backend e banco têm peso relativo de CPU de 2048, com reservas
de memória de 320 MiB e 128 MiB, respectivamente. As reservas protegem parte
do consumo sob pressão e os tetos de memória continuam os mesmos.

O operador autorizou banco vazio. Hibernate mantém a criação/atualização de
schema já estabelecida no projeto. Não importar dados de outros projetos.
MySQL usa volume exclusivo `greentabacaria_mysql-data` e TLS na conexão JDBC.

Gerar os arquivos privados uma única vez com:

```sh
python3 deploy/init-secrets.py /home/guilherme/services/greentabacaria/secrets
```

O helper recusa sobrescrever arquivos existentes e gera credenciais aleatórias
com permissões 600. Somente a conta principal é obrigatória; as duas contas
adicionais originais continuam disponíveis se seus pares de variáveis forem
definidos. Conta parcialmente configurada ou senha vazia impede a inicialização.
Não incluir credenciais no Git, no frontend ou em logs.

No Compose pelo terminal, definir `GREENTAB_SECRETS_DIR` com a pasta privada.
No Portainer, os dois `.env` privados ficam em `/data/greentab-config`, dentro
do volume persistente do próprio Portainer; não colar seus valores no editor.
As variáveis visíveis da stack são apenas `GREENTAB_RELEASE` e
`GREENTAB_HTTP_PORT`. O diretório privado deve ser preservado e protegido.

Validar primeiro em `100.102.45.127:4180`. Após os testes, parar somente a antiga
aplicação do projeto errado e publicar esta stack em `100.102.45.127:4175`.
Assim, as duas rotas Cloudflare existentes continuam no mesmo endereço privado.
Manter os volumes antigos para reversão; não executar `down -v`.

O sistema é administrativo e recebe `X-Robots-Tag: noindex, nofollow`.
Isso não substitui autenticação. Não expor banco, Portainer ou SSH publicamente.

## Correção do estorno

Cada recebimento grava internamente quanto abateu da dívida em
`vendas.divida_abatida`. O estorno devolve esse valor, em vez de criar dívida
pelo valor total da venda. Venda, estoque e caixa passam a compartilhar a
transação; alterações de caixa usam bloqueio pessimista.

Em instalação existente, fazer backup e aplicar uma vez
`backend/src/main/resources/db/manual/V001__sale_debt_effect.sql` antes de
subir o novo backend. A coluna é aditiva e aceita nulo. Não preencher registros
antigos com valores presumidos. Estornar um recebimento antigo sem histórico
retorna HTTP 409 e exige conciliação; o JSON público permanece igual.
Em rollback, preservar a coluna e seus dados. A versão anterior contém o bug
de estorno e não deve receber operações financeiras sem correção.

`python3 deploy/verify.py URL secrets/backend.env --crud` testa operações
temporárias somente em loja vazia e caixa zerado, removendo os próprios
registros ao final. Sem `--crud`, o comando é somente leitura.

## Verificação e limites

Build estático Next.js, pacote Maven e seis testes focados (segurança e estorno)
passaram localmente. O comando de lint original não encontra o pacote ESLint
porque seu arquivo de configuração está na raiz, fora do pacote frontend.
Essa falha anterior não foi escondida nem foram desativadas regras para passar.
Os dois testes SpringBootTest originais dependem de MySQL e credenciais: não
alegar suíte completa sem executá-los com o ambiente necessário.

A conta GitHub `GuilhermeGms3` recebeu acesso de escrita e os commits foram
enviados à `main` do repositório original em 30/11/2026.

## Deploy automático

Fluxo: push na `main` → GitHub Actions → testes com MySQL isolado → build Next
estático → release `homelab-<SHA completo>` → servidor verifica a cada cinco
minutos → backup → imagens Docker → atualização e smoke autenticado.

O workflow `.github/workflows/homelab.yml` também permite execução manual pela
aba Actions. As Actions estão fixadas por SHA e recebem somente `contents:write`
no job que publica releases. Não há chave SSH, senha do servidor ou credenciais
de produção no GitHub. As senhas declaradas no serviço MySQL do workflow servem
apenas ao banco descartável do runner.

O pacote público contém somente o JAR, a exportação estática e os arquivos
explicitamente selecionados no workflow; não inclui `.env` nem dados do banco.
O servidor baixa a release correspondente à revisão atual da `main`, verifica
SHA-256 e recusa caminhos externos, links e arquivos inesperados no pacote.
Uma release em rascunho não é implantada.

`deploy/poll-release.py` fica instalado em
`/home/guilherme/services/greentabacaria/automation/`. O timer de usuário
`greentab-deploy.timer` executa `greentab-deploy.service`, com linger habilitado
para funcionar sem sessão SSH. Não há porta adicional ou webhook público.
O Compose instalado pelo operador permanece fixo: uma release não pode trocar
suas portas, volumes ou caminhos de segredos por meio de um novo Compose.

As imagens têm tags imutáveis por SHA e aliases `production`. No Portainer,
manter `GREENTAB_RELEASE=production` e `GREENTAB_HTTP_PORT=4175`; o script usa
os mesmos aliases. A revisão aplicada é gravada em `automation/deployed.sha`.
O deploy atualiza apenas backend e frontend, preservando MySQL e seus volumes.
O script de automação e o Compose precisam de atualização explícita do operador
quando sua própria configuração mudar; não se substituem a cada release.

Antes de atualizar há um dump privado em `backups/`. Se os serviços ou smoke
falharem, são restauradas as imagens anteriores e a verificação é repetida.
O banco nunca é restaurado automaticamente: alterações de schema futuras
precisam ser compatíveis e revisadas. Commit com falha fica registrado em
`automation/failed.sha`, evitando repetir a mesma atualização a cada ciclo.

Comandos no servidor, como usuário `guilherme`:

```sh
systemctl --user list-timers greentab-deploy.timer
journalctl --user -u greentab-deploy.service -n 60 --no-pager
systemctl --user start greentab-deploy.service
python3 automation/poll-release.py --retry
systemctl --user disable --now greentab-deploy.timer
```

`--retry` repete uma revisão que falhou após corrigir sua causa. O arquivo de
lock impede duas implantações simultâneas. Backups e imagens antigas precisam
de acompanhamento de espaço e retenção conforme o uso real da loja.

Validação da automação: Python 3.12+ e
`python3 -m unittest discover -s deploy/tests -v` cobrem pacote válido, rejeição
de caminhos/segredos/links e restauração das imagens após smoke malsucedido.
O CI executa a suíte Maven completa com banco isolado; o lint legado continua
com a limitação já descrita acima, sem desativação de regras.

## Implantação verificada em 30/11/2026

- Domínio: `https://greentabacaria.com.br`, também com `www`.
- Portainer: ambiente 3, stack gerenciada `greentabacaria`, ID 13.
- Imagens em execução: `greentab-backend:4dff149f2321` e
  `greentab-frontend:4dff149f2321`, com MySQL 8.4; três serviços saudáveis.
- Backup privado anterior à migração em
  `/home/guilherme/services/greentabacaria/backups/before-cashfix.sql`.
- Teste integrado real com MySQL: cadastro/edição/exclusão de produto,
  ajuste de estoque, venda à vista, pagamento a prazo e estornos. Verificado
  retorno ao caixa original para dívida inicial de R$ 0, R$ 10 e R$ 100.
  Registros temporários removidos; loja vazia e caixa zerado.
- Smoke público somente leitura: API sem credenciais responde 401;
  produtos, vendas e caixa autenticados respondem 200; frontend responde 200.
  Login e navegação conferidos no navegador, preservando telas originais.
- A aplicação anterior foi parada sem excluir seus volumes. Serviços TSF
  preservados durante esta troca.

O script identifica suas requisições por `GreenTab-Deployment-Smoke/1.0`;
o agente padrão do urllib recebeu 403 na borda pública, enquanto o navegador
e as requisições identificadas foram aceitos. Nenhuma proteção Cloudflare foi
desativada.

## Permissões dos arquivos estáticos

A extração segura do pacote, sob `umask 077`, pode criar diretórios `0700`.
O frontend precisa copiar a exportação com `--chown=101:101`, pois o Nginx
executa sem root. Copiar esses diretórios como root impede carregar CSS/JS
com HTTP 403, mesmo quando o HTML e a API respondem 200.

## Latência em produção

O timer de usuário `greentab-latency.timer` mede `/health` do Nginx e uma leitura autenticada do estoque pelo endereço privado da VM a cada minuto. O journal registra o tempo de resposta, os códigos HTTP e a pressão de CPU, disco e memória nos últimos 10 segundos. O teste tem prazo de 5 segundos por rota e marca amostras a partir de 1,5 segundo como lentas.

O script usa a credencial já instalada no servidor e registra somente métricas. Ele não grava no estoque nem reinicia os serviços. Instale `check-latency.py` em `~/services/greentabacaria/automation/` e as duas unidades `greentab-latency.*` em `~/.config/systemd/user/`. Depois execute:

```sh
systemctl --user daemon-reload
systemctl --user enable --now greentab-latency.timer
systemctl --user start greentab-latency.service
journalctl --user -u greentab-latency.service --since '1 hour ago' --no-pager
```

### Alertas por WhatsApp

O timer `greentab-alert@green.timer` do usuário da Pipeline usa a sonda
autenticada já instalada e os logs do proxy. Dispara após duas sondas com
falha ou tempo de API acima de três segundos e também sinaliza falhas em
gravações do estoque. A configuração Nginx registra o tempo das gravações
sem incluir URL, parâmetros ou corpo nessa linha. O alerta de gravação
bem-sucedida com atraso depende dessa configuração estar em execução.

No Proxmox, `greentab-alert@host.timer` avalia pressão de disco e taxa de
movimentação de swap. Dispara após três leituras ruins consecutivas. O
timer roda fora da VM e mantém o estado local caso o provedor fique
indisponível. Cada sinal tem fila e intervalo mínimo de cinco minutos
entre tentativas. Os timers apenas leem métricas e enviam avisos.

Instale `check-alerts.py` em `~/.local/lib/greentab/`. Configure
`GREEN_EVOLUTION_URL`, `GREEN_EVOLUTION_INSTANCE`, `GREEN_EVOLUTION_KEY`
e `GREEN_ALERT_PHONE` em `~/.config/greentab/alerts.env` com acesso restrito.
Use uma instância Evolution dedicada e o número confirmado do operador.
Um recibo do provedor indica aceitação. A entrega deve ser conferida no
WhatsApp no teste inicial.

Se Nginx, API e outros serviços da VM ficarem lentos juntos, investigue
também o host Proxmox. Em 30/12/2026, as duas VMs ativas tinham 13.048 MiB
configurados num host com 7.835 MiB disponíveis ao Linux. Os processos QEMU
tinham mais de 5 GiB no swap, que dividia o disco rotacional com as VMs.
O Docker registrou timeouts de healthcheck em vários contêineres na mesma
janela dos 504 da Green.

O dimensionamento foi registrado no Proxmox em 5.120 MiB para a Pipeline
(VM 101) e 1.536 MiB para a Edge Proxy (VM 103). A devolução de memória
começou com as VMs em execução. A memória base ficou pendente para a
próxima parada e partida programadas. Confirme a RAM efetiva pelo balloon,
pois a alteração pode levar tempo sob pressão de disco. Nessas duas VMs,
`shares: 0` impede que o Proxmox volte a aumentar a memória automaticamente
enquanto os novos limites de base ainda estão pendentes. Compare `free -m`,
`vmstat 1 5` e `/proc/pressure/{memory,io}` no host com o journal de latência
da Green. Reavalie o orçamento de RAM antes de iniciar outra VM nesse host.

O CI reproduz permissões restritas e exige que o container sirva todos os
CSS e JavaScript referenciados. O smoke também verifica esses arquivos antes
de aceitar a implantação. A verificação instalada em `automation/verify.py`
no servidor deve acompanhar esse reforço; os dados do banco não são alterados.
