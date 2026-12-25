#!/bin/bash
# Instala o servidor rig-view numa VM Ubuntu da Oracle Cloud (Always Free).
# Uso, dentro da VM:  bash instalar-oracle.sh
set -e
sudo apt-get update -y
sudo apt-get install -y python3 git
cd /opt
sudo git clone https://github.com/arcanjobranco/rig-view.git || (cd rig-view && sudo git pull)
sudo tee /etc/systemd/system/rig-view.service >/dev/null <<'UNIT'
[Unit]
Description=rig-view servidor
After=network.target
[Service]
Environment=PORT=8090
ExecStart=/usr/bin/python3 /opt/rig-view/servidor/servidor.py
Restart=always
User=ubuntu
[Install]
WantedBy=multi-user.target
UNIT
sudo chown -R ubuntu:ubuntu /opt/rig-view
sudo systemctl daemon-reload
sudo systemctl enable --now rig-view
sudo iptables -I INPUT -p tcp --dport 8090 -j ACCEPT || true
echo "rig-view no ar na porta 8090. Teste: curl http://localhost:8090/api/status?conta=teste"
