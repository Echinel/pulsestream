CREATE TABLE IF NOT EXISTS transactions (
    id                BIGINT AUTO_INCREMENT PRIMARY KEY,
    transaction_id    CHAR(36)       NOT NULL,
    batch_id          VARCHAR(30)    NOT NULL,
    customer_id       INT            NOT NULL,
    transaction_type  VARCHAR(20)    NOT NULL,
    amount            DECIMAL(14,2)  NOT NULL,
    currency          CHAR(3)        NOT NULL,
    status            VARCHAR(15)    NOT NULL,
    transaction_time  DATETIME       NOT NULL,
    loaded_at         TIMESTAMP      NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uq_transaction_id (transaction_id),
    INDEX idx_batch_id (batch_id),
    INDEX idx_transaction_time (transaction_time)
);