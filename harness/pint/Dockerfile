FROM php:8.3-cli-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends unzip \
    && rm -rf /var/lib/apt/lists/*
COPY --from=composer:2 /usr/bin/composer /usr/local/bin/composer
WORKDIR /opt/pint
COPY composer.json composer.lock ./
RUN composer install --no-interaction --prefer-dist --no-scripts --no-plugins --no-progress \
    && for extension in json mbstring tokenizer xml; do php -m | grep -qix "$extension"; done \
    && php vendor/bin/pint --version \
    && chmod -R a+rX /opt/pint
LABEL org.critic.pint-version="1.32.3" org.critic.pint-preset="laravel"
ENV HOME=/tmp
USER 10001:10001
WORKDIR /tmp
ENTRYPOINT ["php", "/opt/pint/vendor/bin/pint"]
CMD ["--version"]
