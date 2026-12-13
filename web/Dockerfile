# 非 root 版 Nginx：容器内监听 8080，无需 root 权限即可运行
FROM nginxinc/nginx-unprivileged:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY static/ /usr/share/nginx/html/

EXPOSE 8080
