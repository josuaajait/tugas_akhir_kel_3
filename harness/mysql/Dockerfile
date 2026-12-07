# MySQL mode: same harness, but tests talk to a private MariaDB server (MySQL protocol)
# started inside the candidate container. The SQLite image and its hashes stay untouched.
ARG BASE_IMAGE=critic-laravel:dev
FROM ${BASE_IMAGE}
USER root
RUN apt-get update && apt-get install -y --no-install-recommends mariadb-server \
    && docker-php-ext-install pdo_mysql \
    && rm -rf /var/lib/apt/lists/*
COPY my.cnf /opt/mysql/my.cnf
# Seed the data directory at build time; containers copy it to tmpfs instead of initializing.
RUN mariadb-install-db --no-defaults --user=mysql --datadir=/opt/mysql/seed --skip-test-db \
        --auth-root-authentication-method=normal --innodb-log-file-size=8M > /dev/null \
    && chmod -R a+rX /opt/mysql
COPY database.php /opt/harness/config/database.php
RUN chmod a+r /opt/harness/config/database.php
LABEL org.critic.database="mysql"
USER 10001:10001
