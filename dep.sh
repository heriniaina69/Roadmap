#!/usr/bin/env bash
set -e
docker build -t monapp:latest .
docker rm -f monapp 2>/dev/null || true
docker run -d --name monapp -p 5000:5000 monapp:latest
