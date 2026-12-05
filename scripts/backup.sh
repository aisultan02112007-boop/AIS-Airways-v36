#!/bin/sh
# Ежедневная резервная копия БД (ТЗ 6.10). Хранится отдельно от рабочей БД, 7 дней.
# Cron: 0 3 * * * /path/to/aeroport/scripts/backup.sh
BACKUP_DIR="${BACKUP_DIR:-/var/backups/airport}"
mkdir -p "$BACKUP_DIR"
PGPASSWORD="${DB_PASSWORD:-airport}" pg_dump -h "${DB_HOST:-localhost}" -U "${DB_USER:-airport}" "${DB_NAME:-airport}" \
  | gzip > "$BACKUP_DIR/airport_$(date +%F).sql.gz"
find "$BACKUP_DIR" -name 'airport_*.sql.gz' -mtime +7 -delete
# Восстановление: gunzip -c airport_ДАТА.sql.gz | psql -h localhost -U airport airport
