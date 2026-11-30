# Implantação Green Tabacaria

Fonte: `Raphatc/Sistema_de_gestao_estoque_e-vendas`, base `de5bad1`.
As páginas e componentes visuais permanecem originais. O modo de exportação
estática é opt-in (`STATIC_EXPORT=true`), e `NEXT_PUBLIC_API_URL=same-origin`
conecta o front à API do mesmo domínio. O padrão Render continua disponível
para os ambientes antigos. O Nginx encaminha `/api/` ao Spring Boot.

## Build fora do servidor

1. No frontend: `npm ci`; configurar `STATIC_EXPORT=true`,
   `NEXT_PUBLIC_API_URL=same-origin` e executar `npm run build`.
2. No backend: `./mvnw -Dtest=SecurityConfigTest test` e
   `./mvnw -DskipTests package`, com Java 21.
3. Os Dockerfiles em `deploy/` recebem o JAR e `frontend/out` prontos. Isso evita
   compilar Java/Next dentro do homelab. Os arquivos `.dockerignore` de cada
   Dockerfile limitam o contexto aos artefatos necessários, sem `.env`.

## Runtime

`compose.homelab.yaml` cria a stack independente `greentabacaria`, com Nginx,
Spring Boot e MySQL 8.4. O banco não publica portas; a API só fica acessível
pelo proxy. Limites iniciais: frontend 64 MiB, backend 640 MiB e MySQL 512 MiB.
O Java tem heap máximo de 256 MiB; o MySQL usa buffer pool de 64 MiB e até
25 conexões. Medir o uso real para ajustar sem alterar os outros serviços.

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

## Verificação e limites

Build estático Next.js, pacote Maven e três testes de configuração de segurança
passaram localmente. O comando de lint original não encontra o pacote ESLint
porque seu arquivo de configuração está na raiz, fora do pacote frontend.
Essa falha anterior não foi escondida nem foram desativadas regras para passar.
Os dois testes SpringBootTest originais dependem de MySQL e credenciais: não
alegar suíte completa sem executá-los com o ambiente necessário.

A conta GitHub disponível tem somente leitura no repositório original. Commits
de implantação locais não equivalem a push no repositório do cliente. Deploy
automático depende de acesso autorizado e configuração específica deste projeto.
