FROM nginx:1.27-alpine

ENV PORT=80
ENV USUARIOS_URL=http://usuarios:8001
ENV INVENTARIO_URL=http://inventario:8002
ENV ORDENES_URL=http://ordenes:8003

RUN rm /etc/nginx/conf.d/default.conf
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
