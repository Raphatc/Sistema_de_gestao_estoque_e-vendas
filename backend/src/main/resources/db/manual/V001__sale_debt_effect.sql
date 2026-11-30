-- Aplicar uma vez no MySQL antes de atualizar uma instalação existente.
-- Não presumir abatimento zero para recebimentos antigos: o efeito é desconhecido.
ALTER TABLE vendas ADD COLUMN divida_abatida DOUBLE NULL;
