# Harness 部署文档

**版本**: 1.0.0  
**最后更新**: 2026-03-31  
**适用环境**: Linux (Ubuntu/Debian, CentOS/RHEL)

---

## 📋 目录

1. [系统要求](#系统要求)
2. [快速部署](#快速部署)
3. [生产环境部署](#生产环境部署)
4. [Docker 部署](#docker-部署)
5. [配置说明](#配置说明)
6. [监控与维护](#监控与维护)
7. [故障排查](#故障排查)

---

## 系统要求

### 硬件要求

| 环境 | CPU | 内存 | 磁盘 |
|------|-----|------|------|
| 开发环境 | 2 核 | 4GB | 10GB |
| 生产环境 | 4 核 + | 8GB+ | 50GB+ |

### 软件要求

| 软件 | 版本 | 必需 |
|------|------|------|
| Python | 3.11+ | ✅ |
| Node.js | 18+ | ✅ |
| PostgreSQL | 14+ | ⚠️ 可选 |
| Redis | 6+ | ⚠️ 可选 |
| Nginx | 1.20+ | ⚠️ 可选 |

---

## 快速部署

### 1. 克隆项目

```bash
cd ~/.openclaw
git clone https://github.com/your-org/harness.git
cd harness
```

### 2. 安装依赖

```bash
# 后端依赖
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# 前端依赖（可选）
cd ../frontend
npm install
```

### 3. 配置环境变量

```bash
# 创建环境文件
cp .env.example .env

# 编辑配置
vim .env
```

### 4. 启动服务

```bash
# 开发模式
cd backend
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# 生产模式（使用 Gunicorn）
gunicorn src.main:app \
  -w 4 \
  -k uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --access-logfile /var/log/harness/access.log \
  --error-logfile /var/log/harness/error.log
```

### 5. 验证部署

```bash
# 健康检查
curl http://localhost:8000/health

# 预期输出
{"status":"healthy","tasks_loaded":0}
```

---

## 生产环境部署

### 1. 系统准备

```bash
# 更新系统
sudo apt update && sudo apt upgrade -y

# 安装依赖
sudo apt install -y \
    python3.11 \
    python3.11-venv \
    python3-pip \
    nodejs \
    npm \
    nginx \
    supervisor
```

### 2. 创建系统用户

```bash
sudo useradd -r -s /bin/false harness
sudo mkdir -p /var/log/harness
sudo chown -R harness:harness /var/log/harness
```

### 3. 安装应用

```bash
# 切换到 harness 用户
sudo su - harness

# 克隆代码
cd /opt
git clone https://github.com/your-org/harness.git
cd harness

# 安装依赖
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[prod]"
```

### 4. 配置 Supervisor

```bash
# 创建 Supervisor 配置
sudo vim /etc/supervisor/conf.d/harness.conf
```

```ini
[program:harness]
command=/opt/harness/.venv/bin/gunicorn src.main:app \
    -w 4 \
    -k uvicorn.workers.UvicornWorker \
    --bind 127.0.0.1:8000 \
    --timeout 120 \
    --max-requests 1000 \
    --max-requests-jitter 100
directory=/opt/harness
user=harness
autostart=true
autorestart=true
stopasgroup=true
killasgroup=true
numprocs=1
stdout_logfile=/var/log/harness/harness.out.log
stderr_logfile=/var/log/harness/harness.err.log
```

```bash
# 启动服务
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start harness
```

### 5. 配置 Nginx

```bash
# 创建 Nginx 配置
sudo vim /etc/nginx/sites-available/harness
```

```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    # 日志
    access_log /var/log/harness/nginx.access.log;
    error_log /var/log/harness/nginx.error.log;
    
    # 客户端大小限制
    client_max_body_size 100M;
    
    # 后端代理
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_redirect off;
        
        # 超时设置
        proxy_connect_timeout 60s;
        proxy_send_timeout 120s;
        proxy_read_timeout 120s;
    }
    
    # WebSocket 支持
    location /ws {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "Upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        
        # WebSocket 超时
        proxy_read_timeout 86400s;
        proxy_send_timeout 86400s;
    }
    
    # 静态文件（如果有前端）
    location /static {
        alias /opt/harness/frontend/out/static;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
}
```

```bash
# 启用配置
sudo ln -s /etc/nginx/sites-available/harness /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### 6. 配置 SSL（推荐）

```bash
# 使用 Let's Encrypt
sudo apt install certbot python3-certbot-nginx -y
sudo certbot --nginx -d your-domain.com

# 自动续期
sudo crontab -e
# 添加：0 3 * * * certbot renew --quiet
```

---

## Docker 部署

### 1. Dockerfile

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# 安装依赖
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# 创建用户
RUN useradd -m -u 1000 harness && \
    chown -R harness:harness /app
USER harness

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# 启动命令
CMD ["gunicorn", "src.main:app", \
     "-w", "4", \
     "-k", "uvicorn.workers.UvicornWorker", \
     "--bind", "0.0.0.0:8000"]
```

### 2. Docker Compose

```yaml
# docker-compose.yml
version: '3.8'

services:
  harness:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: harness-backend
    restart: unless-stopped
    ports:
      - "8000:8000"
    environment:
      - ENV=production
      - DATABASE_URL=postgresql://user:pass@db:5432/harness
      - REDIS_URL=redis://redis:6379
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
    depends_on:
      - db
      - redis
    networks:
      - harness-network

  db:
    image: postgres:14-alpine
    container_name: harness-db
    restart: unless-stopped
    environment:
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
      - POSTGRES_DB=harness
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks:
      - harness-network

  redis:
    image: redis:6-alpine
    container_name: harness-redis
    restart: unless-stopped
    volumes:
      - redis_data:/data
    networks:
      - harness-network

  nginx:
    image: nginx:alpine
    container_name: harness-nginx
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - harness
    networks:
      - harness-network

volumes:
  postgres_data:
  redis_data:

networks:
  harness-network:
    driver: bridge
```

### 3. 部署命令

```bash
# 构建并启动
docker-compose up -d

# 查看日志
docker-compose logs -f harness

# 健康检查
curl http://localhost:8000/health

# 停止服务
docker-compose down

# 更新部署
docker-compose pull
docker-compose up -d
```

---

## 配置说明

### 环境变量

| 变量 | 说明 | 默认值 | 必需 |
|------|------|--------|------|
| `ENV` | 运行环境 | `development` | ❌ |
| `DATABASE_URL` | 数据库连接 | - | ⚠️ |
| `REDIS_URL` | Redis 连接 | - | ⚠️ |
| `SECRET_KEY` | 加密密钥 | - | ✅ |
| `DEBUG` | 调试模式 | `false` | ❌ |
| `ALLOWED_HOSTS` | 允许的主机 | `*` | ❌ |
| `CORS_ORIGINS` | CORS 源 | - | ❌ |

### 配置文件

```bash
# .env 示例
ENV=production
DATABASE_URL=postgresql://user:pass@localhost:5432/harness
REDIS_URL=redis://localhost:6379
SECRET_KEY=your-secret-key-here
DEBUG=false
ALLOWED_HOSTS=your-domain.com
CORS_ORIGINS=https://your-domain.com
```

---

## 监控与维护

### 1. 日志管理

```bash
# 查看实时日志
tail -f /var/log/harness/harness.out.log
tail -f /var/log/harness/harness.err.log

# 日志轮转配置
sudo vim /etc/logrotate.d/harness
```

```
/var/log/harness/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 0640 harness harness
    postrotate
        supervisorctl signal HUP harness > /dev/null 2>&1 || true
    endscript
}
```

### 2. 性能监控

```bash
# 系统资源
htop
iotop

# 进程监控
ps aux | grep harness

# 端口监听
netstat -tlnp | grep 8000
```

### 3. 健康检查脚本

```bash
#!/bin/bash
# health_check.sh

HEALTH_URL="http://localhost:8000/health"
MAX_RESPONSE_TIME=5000  # 5 秒

response=$(curl -s -o /dev/null -w "%{http_code}:%{time_total}" $HEALTH_URL)
http_code=$(echo $response | cut -d: -f1)
response_time=$(echo $response | cut -d: -f2)

if [ "$http_code" != "200" ]; then
    echo "ERROR: Health check failed (HTTP $http_code)"
    exit 1
fi

if (( $(echo "$response_time > $MAX_RESPONSE_TIME" | bc -l) )); then
    echo "WARNING: Slow response (${response_time}s)"
    exit 2
fi

echo "OK: Health check passed (${response_time}s)"
exit 0
```

### 4. 自动备份

```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="/backup/harness"
DATE=$(date +%Y%m%d_%H%M%S)

# 备份数据库
pg_dump $DATABASE_URL > $BACKUP_DIR/db_$DATE.sql

# 备份配置文件
tar -czf $BACKUP_DIR/config_$DATE.tar.gz \
    /opt/harness/.env \
    /etc/nginx/sites-available/harness \
    /etc/supervisor/conf.d/harness.conf

# 清理旧备份（保留 30 天）
find $BACKUP_DIR -name "*.sql" -mtime +30 -delete
find $BACKUP_DIR -name "*.tar.gz" -mtime +30 -delete
```

---

## 故障排查

### 常见问题

#### 1. 服务无法启动

```bash
# 检查端口占用
sudo lsof -i :8000

# 检查日志
tail -100 /var/log/harness/harness.err.log

# 检查依赖
source .venv/bin/activate
pip install -e ".[dev]"
```

#### 2. WebSocket 连接失败

```bash
# 检查 Nginx 配置
nginx -t

# 验证 WebSocket 升级
curl -i -N \
    -H "Connection: Upgrade" \
    -H "Upgrade: websocket" \
    -H "Sec-WebSocket-Key: SGVsbG8sIHdvcmxkIQ==" \
    -H "Sec-WebSocket-Version: 13" \
    http://localhost:8000/ws
```

#### 3. 性能下降

```bash
# 检查系统负载
uptime
top

# 检查数据库连接
psql -c "SELECT count(*) FROM pg_stat_activity;"

# 检查慢查询
tail -100 /var/log/postgresql/postgresql-*.log | grep "duration:"
```

#### 4. 内存泄漏

```bash
# 监控内存使用
watch -n 1 'ps aux | grep harness'

# 分析内存
pip install memory-profiler
python -m memory_profiler src/main.py
```

---

## 升级指南

### 版本升级

```bash
# 备份当前版本
cd /opt
cp -r harness harness.backup.$(date +%Y%m%d)

# 拉取新版本
cd harness
git pull origin main

# 更新依赖
source .venv/bin/activate
pip install -U -e ".[dev]"

# 数据库迁移（如果有）
alembic upgrade head

# 重启服务
sudo supervisorctl restart harness

# 验证
curl http://localhost:8000/health
```

---

## 安全建议

### 1. 防火墙配置

```bash
# UFW (Ubuntu)
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw enable

# Firewalld (CentOS)
sudo firewall-cmd --permanent --add-service=ssh
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --reload
```

### 2. 安全加固

```bash
# 禁用 root SSH 登录
sudo vim /etc/ssh/sshd_config
# PermitRootLogin no

# 启用 Fail2Ban
sudo apt install fail2ban -y
sudo systemctl enable fail2ban
sudo systemctl start fail2ban
```

### 3. 定期更新

```bash
# 系统更新
sudo apt update && sudo apt upgrade -y

# 依赖更新
pip list --outdated
pip install --upgrade -r requirements.txt
```

---

## 相关文档

- [QUICKSTART.md](QUICKSTART.md) - 快速开始
- [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md) - 性能测试报告
- [README.md](README.md) - 项目说明

---

**部署支持**: 如有问题，请查看日志或联系技术支持  
**文档版本**: 1.0.0  
**最后更新**: 2026-03-31
