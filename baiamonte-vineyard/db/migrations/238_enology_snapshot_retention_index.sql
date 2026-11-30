-- Add an online index for the existing 90-day snapshot retention query.
ALTER TABLE enology_additive_prediction_snapshots
    ADD INDEX IF NOT EXISTS ix_enology_prediction_estate_age (estate_id, predicted_at, id),
    ALGORITHM=INPLACE, LOCK=NONE;
