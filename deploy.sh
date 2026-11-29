#!/usr/bin/env bash
# 一键部署：构建镜像、启动服务、首次初始化数据库
set -euo pipefail

cd "$(dirname "$0")"

if ! command -v docker >/dev/null 2>&1; then
    echo "未找到 docker，请先安装 Docker 与 compose 插件"
    exit 1
fi

if [ ! -f .env ]; then
    echo "缺少 .env，请先 cp .env.example .env 并填写数据库、Milvus 与模型密钥"
    exit 1
fi

# 必填项校验，避免带着占位符启动
missing=0
for key in DB_HOST DB_PASSWORD JWT_SECRET_KEY DEEPSEEK_API_KEY DASHSCOPE_API_KEY; do
    value=$(grep -E "^${key}=" .env | cut -d= -f2- || true)
    if [ -z "${value}" ] || [ "${value}" = "change-me" ]; then
        echo "请先在 .env 中设置 ${key}"
        missing=1
    fi
done
if [ "${missing}" -ne 0 ]; then
    exit 1
fi

# 数据库与向量库部署在宿主机，不应指向 compose 内部服务名
for key in DB_HOST MILVUS_HOST; do
    value=$(grep -E "^${key}=" .env | cut -d= -f2- || true)
    case "${value}" in
        postgres|milvus)
            echo "${key} 仍指向 compose 服务名 ${value}，请改为宿主机的实际 IP"
            missing=1
            ;;
    esac
done
if [ "${missing}" -ne 0 ]; then
    exit 1
fi

echo "构建镜像…"
docker compose build

echo "启动服务…"
docker compose up -d

echo "等待后端就绪…"
ready=0
for _ in $(seq 1 60); do
    if curl -fsS http://127.0.0.1:8000/api/health >/dev/null 2>&1; then
        ready=1
        break
    fi
    sleep 2
done

if [ "${ready}" -ne 1 ]; then
    echo "后端启动超时，查看日志：docker compose logs --tail=80 api"
    exit 1
fi

# 已有数据时脚本内部会跳过，可重复执行
docker compose exec -T api python scripts/init_db.py --seed

host_ip=$(hostname -I 2>/dev/null | awk '{print $1}')
echo ""
echo "部署完成：http://${host_ip:-<虚拟机IP>}/"
echo "接口文档：http://${host_ip:-<虚拟机IP>}:8000/docs"
