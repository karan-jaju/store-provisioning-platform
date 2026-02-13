FROM bitnami/wordpress:latest

USER root

COPY setup-store.sh /docker-entrypoint-init.d/
RUN chmod +x /docker-entrypoint-init.d/setup-store.sh

USER 1001