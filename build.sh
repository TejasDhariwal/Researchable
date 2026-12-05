#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python ResearchFlow/manage.py collectstatic --no-input
python ResearchFlow/manage.py migrate