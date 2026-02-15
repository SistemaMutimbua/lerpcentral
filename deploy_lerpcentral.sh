#!/bin/bash

# =========================
# VARIÁVEIS CONFIGURÁVEIS
# =========================
PROJECT_NAME="lerpcentral"
PROJECT_USER="lerp"
PROJECT_DIR="/home/$PROJECT_USER/$PROJECT_NAME"
REPO_URL="https://seu-repo-git.git"
DOMAIN="seu-dominio.com"
POSTGRES_DB="lerpcentral"
POSTGRES_USER="lerpuser"
POSTGRES_PASSWORD="SUA_SENHA_SEGURA"

# =========================
# ATUALIZAR SISTEMA
# =========================
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-pip python3-venv python3-dev build-essential libpq-dev git curl nginx ufw postgresql postgresql-contrib certbot python3-certbot-nginx

# =========================
# CRIAR USUÁRIO E PASTAS
# =========================
sudo adduser --disabled-password --gecos "" $PROJECT_USER
sudo mkdir -p $PROJECT_DIR
sudo chown -R $PROJECT_USER:$PROJECT_USER $PROJECT_DIR

# =========================
# CONFIGURAR POSTGRES
# =========================
sudo -u postgres psql <<EOF
CREATE DATABASE $POSTGRES_DB;
CREATE USER $POSTGRES_USER WITH PASSWORD '$POSTGRES_PASSWORD';
ALTER ROLE $POSTGRES_USER SET client_encoding TO 'utf8';
ALTER ROLE $POSTGRES_USER SET default_transaction_isolation TO 'read committed';
ALTER ROLE $POSTGRES_USER SET timezone TO 'Africa/Maputo';
GRANT ALL PRIVILEGES ON DATABASE $POSTGRES_DB TO $POSTGRES_USER;
\q
EOF

# =========================
# CLONAR PROJETO E VENV
# =========================
sudo -u $PROJECT_USER -H bash <<EOF
cd $PROJECT_DIR
git clone $REPO_URL .
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
EOF

# =========================
# MIGRAR BANCO E COLETAR ESTÁTICOS
# =========================
sudo -u $PROJECT_USER -H bash <<EOF
cd $PROJECT_DIR
source venv/bin/activate
python manage.py migrate
python manage.py collectstatic --noinput
EOF

# =========================
# CRIAR SERVICE GUNICORN
# =========================
sudo tee /etc/systemd/system/$PROJECT_NAME.service > /dev/null <<EOF
[Unit]
Description=$PROJECT_NAME Gunicorn Service
After=network.target

[Service]
User=$PROJECT_USER
Group=$PROJECT_USER
WorkingDirectory=$PROJECT_DIR
Environment="PATH=$PROJECT_DIR/venv/bin"
ExecStart=$PROJECT_DIR/venv/bin/gunicorn --workers 3 --bind unix:$PROJECT_DIR/$PROJECT_NAME.sock lerpCentral.wsgi:application

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl start $PROJECT_NAME
sudo systemctl enable $PROJECT_NAME
sudo systemctl status $PROJECT_NAME

# =========================
# CONFIGURAR NGINX
# =========================
sudo tee /etc/nginx/sites-available/$PROJECT_NAME > /dev/null <<EOF
server {
    listen 80;
    server_name $DOMAIN;

    location = /favicon.ico { access_log off; log_not_found off; }
    location /static/ {
        root $PROJECT_DIR;
    }

    location /media/ {
        root $PROJECT_DIR;
    }

    location / {
        include proxy_params;
        proxy_pass http://unix:$PROJECT_DIR/$PROJECT_NAME.sock;
    }
}
EOF

sudo ln -s /etc/nginx/sites-available/$PROJECT_NAME /etc/nginx/sites-enabled
sudo nginx -t
sudo systemctl restart nginx
sudo ufw allow 'Nginx Full'

# =========================
# HTTPS LET'S ENCRYPT
# =========================
sudo certbot --nginx -d $DOMAIN --non-interactive --agree-tos -m seu-email@dominio.com
sudo systemctl reload nginx

echo "✅ LerpCentral deploy completo! Acesse https://$DOMAIN"
