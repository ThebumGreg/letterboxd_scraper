-- A share can have its own SMB login (a NAS is not the Unraid server), and can warn when its free space runs low.
ALTER TABLE storage_root ADD COLUMN own_login INTEGER NOT NULL DEFAULT 0;      -- 1: the workers mount it with /etc/synchub-<name>.cred, a login stored just for this share
ALTER TABLE storage_root ADD COLUMN alert_free_gb INTEGER;                      -- tell the administrators when the share has less than this free (NULL = never)
ALTER TABLE storage_root ADD COLUMN alert_free_percent INTEGER;                 -- ... or less than this share of its size
