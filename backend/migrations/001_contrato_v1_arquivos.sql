-- Migração 001: alinha o banco ao contrato v1 e cria a tabela de arquivos.
-- Pode rodar mais de uma vez sem quebrar (usa IF NOT EXISTS).
-- Rode no DBeaver ou com: psql "$DATABASE_URL" -f migrations/001_contrato_v1_arquivos.sql

BEGIN;
SET search_path TO newgate;

-- Perfil público do tatuador (contrato: TatuadorPublico.bio)
ALTER TABLE tatuador ADD COLUMN IF NOT EXISTS bio TEXT;

-- Agendamento: horário exato, situação e data de criação
ALTER TABLE agendamento ADD COLUMN IF NOT EXISTS horario TIME;
ALTER TABLE agendamento ADD COLUMN IF NOT EXISTS status VARCHAR(20) NOT NULL DEFAULT 'pendente';
ALTER TABLE agendamento ADD COLUMN IF NOT EXISTS criado_em TIMESTAMPTZ NOT NULL DEFAULT now();

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_agendamento_status') THEN
        ALTER TABLE agendamento ADD CONSTRAINT ck_agendamento_status
            CHECK (status IN ('pendente', 'confirmado', 'recusado', 'cancelado', 'concluido'));
    END IF;
END $$;

-- Campos do formulário antigo que não estão no contrato v1: deixam de ser obrigatórios.
-- (Se a equipe decidir manter estilo/local do corpo, é só voltar a enviá-los.)
DO $$
DECLARE coluna TEXT;
BEGIN
    FOREACH coluna IN ARRAY ARRAY['id_estilo', 'local_corpo', 'periodo'] LOOP
        IF EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_schema = 'newgate' AND table_name = 'agendamento' AND column_name = coluna) THEN
            EXECUTE format('ALTER TABLE agendamento ALTER COLUMN %I DROP NOT NULL', coluna);
        END IF;
    END LOOP;
END $$;

-- Tabela única de arquivos (referências + autorização do responsável).
-- O tipo de id_agendamento é copiado da tabela agendamento (serve para INT ou UUID).
DO $$
DECLARE tipo_id TEXT;
BEGIN
    SELECT format_type(atttypid, atttypmod) INTO tipo_id
    FROM pg_attribute
    WHERE attrelid = 'newgate.agendamento'::regclass AND attname = 'id_agendamento';

    EXECUTE format($sql$
        CREATE TABLE IF NOT EXISTS arquivo (
            id_arquivo          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            id_agendamento      %s NOT NULL REFERENCES agendamento (id_agendamento) ON DELETE CASCADE,
            tipo                VARCHAR(30)  NOT NULL CHECK (tipo IN ('referencia', 'autorizacao_responsavel')),
            nome_original       VARCHAR(255) NOT NULL,
            chave_armazenamento VARCHAR(255) NOT NULL UNIQUE,
            mime_type           VARCHAR(100) NOT NULL,
            tamanho_bytes       INTEGER      NOT NULL CHECK (tamanho_bytes > 0),
            criado_em           TIMESTAMPTZ  NOT NULL DEFAULT now()
        )
    $sql$, tipo_id);
END $$;

CREATE INDEX IF NOT EXISTS ix_arquivo_agendamento ON arquivo (id_agendamento);

-- Consulta de conflito de horário (só agendamentos confirmados bloqueiam)
CREATE INDEX IF NOT EXISTS ix_agendamento_horario_confirmado
    ON agendamento (id_tatuador, data_preferida, horario)
    WHERE status = 'confirmado';

COMMIT;

-- As tabelas antigas "referencia" e "responsavel" não são mais usadas pela API.
-- Depois de migrar os dados que existirem nelas, podem ser removidas.
