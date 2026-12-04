-- banco.sql
-- Cria o banco petcare, as tabelas e os dados de exemplo.
-- Pode rodar quantas vezes quiser: as tabelas são apagadas e recriadas.
--
-- Pelo terminal:  mysql -u root < banco.sql
-- Pelo phpMyAdmin: aba Importar e escolher este arquivo.

SET NAMES utf8mb4;

CREATE DATABASE IF NOT EXISTS petcare
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE petcare;

-- A ordem importa por causa das chaves estrangeiras
DROP TABLE IF EXISTS tokens;
DROP TABLE IF EXISTS pets;
DROP TABLE IF EXISTS usuarios;
DROP TABLE IF EXISTS tutores;


-- TABELAS

CREATE TABLE tutores (
    id       INT AUTO_INCREMENT PRIMARY KEY,
    nome     VARCHAR(100) NOT NULL,
    telefone VARCHAR(20)  NOT NULL,
    email    VARCHAR(254) NOT NULL UNIQUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE pets (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    nome            VARCHAR(60) NOT NULL,
    especie         ENUM('cachorro', 'gato', 'ave', 'roedor', 'outro') NOT NULL,
    raca            VARCHAR(60) NULL,
    data_nascimento DATE NOT NULL,
    peso_kg         DECIMAL(5,2) NOT NULL,
    tutor_id        INT NOT NULL,
    -- Tutor com pets não pode ser excluído (a API responde 409)
    CONSTRAINT fk_pets_tutor FOREIGN KEY (tutor_id)
        REFERENCES tutores (id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE usuarios (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    nome       VARCHAR(100) NOT NULL,
    email      VARCHAR(254) NOT NULL UNIQUE,
    senha_hash VARCHAR(255) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE tokens (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT NOT NULL,
    token      VARCHAR(64) NOT NULL UNIQUE,
    expira_em  DATETIME NOT NULL,
    CONSTRAINT fk_tokens_usuario FOREIGN KEY (usuario_id)
        REFERENCES usuarios (id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- DADOS DE EXEMPLO

INSERT INTO tutores (nome, telefone, email) VALUES
    ('Ana Souza',       '(61) 99999-0001', 'ana.souza@email.com'),
    ('Bruno Lima',      '(61) 99999-0002', 'bruno.lima@email.com'),
    ('Carla Mendes',    '(61) 99999-0003', 'carla.mendes@email.com'),
    ('Diego Ferreira',  '(61) 99999-0004', 'diego.ferreira@email.com'),
    ('Eduarda Rocha',   '(61) 99999-0005', 'eduarda.rocha@email.com'),
    ('Felipe Alves',    '(61) 99999-0006', 'felipe.alves@email.com');

-- O Felipe (tutor 6) fica sem pets de propósito, para testar a exclusão
INSERT INTO pets (nome, especie, raca, data_nascimento, peso_kg, tutor_id) VALUES
    ('Thor',    'cachorro', 'Labrador',        '2019-03-15', 32.50, 1),
    ('Mel',     'gato',     'Siamês',          '2020-07-22',  4.20, 1),
    ('Bidu',    'cachorro', 'Poodle',          '2018-11-05',  7.80, 2),
    ('Luna',    'gato',     NULL,              '2021-01-30',  3.90, 2),
    ('Pipoca',  'roedor',   'Hamster sírio',   '2023-02-10',  0.15, 3),
    ('Rex',     'cachorro', 'Pastor Alemão',   '2017-06-18', 38.00, 3),
    ('Piu',     'ave',      'Calopsita',       '2022-09-12',  0.09, 3),
    ('Nina',    'gato',     'Persa',           '2019-12-01',  4.80, 4),
    ('Toby',    'cachorro', NULL,              '2020-04-25', 12.30, 4),
    ('Dorothy', 'outro',    'Tartaruga',       '2015-08-08',  1.20, 5),
    ('Fred',    'roedor',   'Porquinho-da-índia', '2022-05-14', 0.95, 5),
    ('Bela',    'cachorro', 'Golden Retriever', '2021-10-03', 28.40, 5);

-- Usuário de teste: funcionario@petcare.com / petcare123
-- (hash gerado com bcrypt, a senha não fica gravada em texto puro)
INSERT INTO usuarios (nome, email, senha_hash) VALUES
    ('Funcionário Teste', 'funcionario@petcare.com',
     '$2b$12$9mNdha5eYFiHUzOpYNv0/uw97mntex.oRHxtXJ5sVyUVljXwm3lNO');

-- Token já vencido, só para o requisicoes.http testar o caso de expiração
INSERT INTO tokens (usuario_id, token, expira_em) VALUES
    (1, '6995c264200b2f1114687618fef6335d026f87a4b3500614e0506c2201834e4a', '2020-01-01 00:00:00');
