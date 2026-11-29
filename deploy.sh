#!/usr/bin/env bash
set -euo pipefail

if [[ ! -f backend/.env.production ]]; then
  echo "Erro: backend/.env.production não existe."
  exit 1
fi

chmod 600 backend/.env.production
docker compose -f docker-compose.prod.yml up -d --build
