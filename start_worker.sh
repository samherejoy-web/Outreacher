#!/bin/bash
# RQ Worker Start Script

cd /app/backend

# Ensure Redis is running
if ! redis-cli ping > /dev/null 2>&1; then
    echo "Starting Redis..."
    redis-server --daemonize yes
    sleep 2
fi

# Start RQ worker
echo "Starting RQ worker..."
rq worker --url redis://localhost:6379/0 > /var/log/rq_worker.log 2>&1 &

echo "RQ worker started. Check logs at /var/log/rq_worker.log"
