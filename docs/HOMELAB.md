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

A conta GitHub disponível tem somente leitura no repositório original. Commits
de implantação locais não equivalem a push no repositório do cliente. Deploy
automático depende de acesso autorizado e configuração específica deste projeto.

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
