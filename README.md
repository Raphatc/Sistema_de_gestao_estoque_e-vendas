# # Sistema completo de gestÃ£o de estoque, vendas, caixa e relatÃ³rios

O projeto combina um backend em Java com Spring Boot e um frontend em Next.js para gerenciar produtos, vendas, pagamentos e controle financeiro de forma simples e rÃ¡pida.

## VisÃ£o geral

A aplicaÃ§Ã£o permite:

- cadastrar e controlar produtos no estoque
- registrar vendas e ajustar preÃ§os
- acompanhar pagamentos Ã  vista e a prazo
- controlar saldo, gasto com mercadoria e dÃ­vida do caixa
- visualizar indicadores e relatÃ³rios do desempenho da loja
- gerar uma tabela de cardÃ¡pio para clientes

## Funcionalidades principais

- GestÃ£o de catÃ¡logo de produtos
- Cadastro de marcas, sabores e preÃ§os
- Ajuste manual de estoque
- Registro de vendas com faturamento e lucro
- Controle de vendas a prazo com data de vencimento
- Pagamento de fiados diretamente pelo painel
- Dashboard com estatÃ­sticas do perÃ­odo
- GeraÃ§Ã£o de mensagem para WhatsApp / cardÃ¡pio
- AutenticaÃ§Ã£o bÃ¡sica com usuÃ¡rios administrativos

## Stack tecnolÃ³gico

### Frontend
- Next.js 16
- React 19
- Tailwind CSS
- Recharts
- Lucide React

### Backend
- Java 21
- Spring Boot 4.1.0
- Spring Web MVC
- Spring Data JPA
- Spring Security
- MySQL (configuraÃ§Ã£o principal)
- PostgreSQL tambÃ©m presente nas dependÃªncias

## Estrutura do projeto

```text
.
â”œâ”€â”€ backend/
â”‚   â”œâ”€â”€ src/
â”‚   â”œâ”€â”€ pom.xml
â”‚   â””â”€â”€ mvnw
â”œâ”€â”€ frontend/
â”‚   â”œâ”€â”€ src/
â”‚   â”œâ”€â”€ package.json
â”‚   â”œâ”€â”€ .env.example
â”‚   â””â”€â”€ next.config.ts
â”œâ”€â”€ README.md
â””â”€â”€ Dockerfile
```

## Requisitos

- Java 21+
- Maven ou wrapper do projeto (`./mvnw`)
- Node.js 20+
- npm
- MySQL em execuÃ§Ã£o

## ConfiguraÃ§Ã£o do backend

O backend lÃª as variÃ¡veis de ambiente a seguir:

```bash
export SPRING_DATASOURCE_URL=jdbc:mysql://localhost:3306/
export SPRING_DATASOURCE_USERNAME=seu_usuario
export SPRING_DATASOURCE_PASSWORD=sua_senha
```

Se preferir, tambÃ©m Ã© possÃ­vel ajustar os valores diretamente em `backend/src/main/resources/application.properties`.


A aplicaÃ§Ã£o ficarÃ¡ disponÃ­vel em:

```text
http://localhost:3000
```

## Autenticação

O sistema usa autenticação HTTP Basic com usuários em memória.

Configure no ambiente do backend:

```text
APP_USER_1_USERNAME=Rafael
APP_USER_1_PASSWORD=senha-forte
APP_USER_2_USERNAME=Amanda
APP_USER_2_PASSWORD=senha-forte
APP_USER_3_USERNAME=Caua
APP_USER_3_PASSWORD=senha-forte
```

Os valores reais devem ser definidos no painel de variáveis da hospedagem ou no ambiente local. Não os adicione ao repositório.

## Fluxo principal do sistema

1. Faça login na interface web.
2. Cadastre produtos no catálogo com marca, sabor, estoque e preços.
3. Ajuste o estoque conforme compras e vendas.
4. Registre vendas e pagamentos.
5. Acompanhe o dashboard para faturamento, lucro e pendências.
6. Consulte alertas de vendas a prazo e marque pagamentos realizados.
7. Geração de cardápio / mensagem para clientes.

## Endpoints principais

### Produtos

— lista todos os produtos
— cadastra produto
— remove produto
— ajusta quantidade em estoque
— atualiza preços
— registra venda
— desfaz última venda
— registra venda retroativa

### Vendas

— lista vendas
— desfaz venda por ID
— marca venda a prazo como paga

### Caixa

— consulta saldo e gastos
— atualiza caixa

## Observações importantes

- O frontend usa a URL do backend via `NEXT_PUBLIC_API_URL`, com fallback para deployment em Render/Vercel.
- A aplicação foi pensada para uso interno de gestão de loja, com foco em operação rápida e controle financeiro.
- O projeto está organizado em dois módulos independentes: `backend` e `frontend`.

## Licença

Este projeto não possui licença pública definida no repositório.

## Autor

Projeto desenvolvido para gestão operacional de uma loja com controle de estoque, finanças e vendas.