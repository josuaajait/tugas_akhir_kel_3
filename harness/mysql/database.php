<?php
// MySQL mode. The container has no network, so the server runs inside it on a unix socket;
// it is started on the first config load and reused by every later test in the same process.
$socket = '/work/mysql/mysqld.sock';
if (!file_exists($socket)) {
    if (!is_dir('/work/mysql/data')) {
        @mkdir('/work/mysql', 0700, true);
        exec('cp -R /opt/mysql/seed /work/mysql/data', $output, $code);
        if ($code !== 0) throw new RuntimeException('Cannot stage MySQL data directory');
        exec('mariadbd --defaults-file=/opt/mysql/my.cnf > /dev/null 2>&1 &');
    }
    for ($i = 0; $i < 300 && !file_exists($socket); $i++) usleep(100000);
    if (!file_exists($socket)) {
        throw new RuntimeException("MySQL did not start:\n".@file_get_contents('/work/mysql/error.log'));
    }
    (new PDO("mysql:unix_socket=$socket", 'root', ''))
        ->exec('CREATE DATABASE IF NOT EXISTS critic CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci');
}
return [
    'default' => 'mysql',
    'connections' => [
        'mysql' => ['driver' => 'mysql', 'unix_socket' => $socket, 'database' => 'critic',
                    'username' => 'root', 'password' => '', 'charset' => 'utf8mb4',
                    'collation' => 'utf8mb4_unicode_ci', 'prefix' => '', 'strict' => true, 'engine' => null],
    ],
    'migrations' => ['table' => 'migrations', 'update_date_on_publish' => true],
];
