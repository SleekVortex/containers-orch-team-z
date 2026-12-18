# ЛР 3. Nextcloud и PostgreSQL в Kubernetes

## Запуск

Нужны локальный кластер, kubectl и OpenSSL. Например, запустите `minikube start` и проверьте текущий контекст командой `kubectl config current-context`. Ниже все команды выполняются из папки `lab3`.

Создайте два файла с паролями один раз для новой установки. Kustomize соберет из них объекты Secret, а Git пропустит файлы по правилам в [.gitignore](.gitignore).

```sh
umask 077
printf 'POSTGRES_USER=cloudapp\nPOSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 24)" > postgres.env
printf 'NEXTCLOUD_ADMIN_PASSWORD=%s\n' "$(openssl rand -hex 24)" > nextcloud.env
kubectl create namespace lab3
kubectl -n lab3 apply -k .
kubectl -n lab3 rollout status deployment/postgres --timeout=5m
kubectl -n lab3 rollout status deployment/nextcloud --timeout=10m
kubectl -n lab3 get pods,svc,configmap,secret
```

[ConfigMap](config.yml) задают имя базы, адрес PostgreSQL, доверенные адреса Nextcloud, имя администратора и параметр обновления. Имя базы продублировано в `nextcloud-config`, а логин и пароль базы — в секрет `nextcloud-login`. Каждый под получает настройки только из своих ресурсов: `envFrom` Nextcloud ссылается на `nextcloud-config` и `nextcloud-login`. Пароль администратора нужен только Nextcloud. Секреты собираются из env-файлов по [kustomization.yaml](kustomization.yaml): `nextcloud-login` берет учетные данные базы из `postgres.env`, а пароль администратора — из `nextcloud.env`.

[PostgreSQL](postgres.yml) доступен внутри кластера по имени `postgres`. [Nextcloud](nextcloud.yml) открывает порт 80. При первой установке Kubernetes дает приложению до десяти минут на запуск. Затем liveness-проба проверяет TCP-порт Apache, а readiness-проба читает таблицу пользователей в PostgreSQL. Если база недоступна, Service убирает под из готовых адресов, а веб-сервер продолжает работать.

## Вход и проверка

```sh
kubectl -n lab3 port-forward service/nextcloud 18083:80
```

Оставьте команду в терминале и откройте <http://127.0.0.1:18083>. Для входа используйте `labadmin` и значение `NEXTCLOUD_ADMIN_PASSWORD` из локального файла `nextcloud.env`.

Проверяли в отдельном локальном кластере k3d на Kubernetes 1.31.5. Оба пода перешли в состояние `1/1 Running`. Страница `/status.php` вернула версию Nextcloud 34.0.6 и `installed: true`. Под учетной записью `labadmin` открылся раздел «Файлы».

![Форма входа Nextcloud](screenshots/login.jpg)

![Раздел «Файлы» после входа](screenshots/files.jpg)

## Вопросы

**Важен ли порядок применения манифестов?** Service можно создать до Deployment. Kubernetes сопоставит их по меткам, когда появится готовый под. Пока нет ConfigMap или Secret, на которые ссылается контейнер, kubelet не сможет запустить его. Когда настройки появятся, kubelet повторит попытку. Для первой установки Nextcloud также нужна работающая база. Команда `apply -k .` создает весь набор объектов, а `rollout status` позволяет дождаться готовности.

**Что произойдет после уменьшения числа реплик PostgreSQL до нуля и возврата к одной?** В этой лабе каталог базы смонтирован как `emptyDir`. Он переживает перезапуск контейнера в том же поде, но удаляется вместе с подом. Новая реплика PostgreSQL создаст пустую базу. Под Nextcloud сохранит свою конфигурацию, а таблицы и пользователи исчезнут. Для сохранения базы между подами нужен PersistentVolumeClaim.

На одноразовой установке это можно воспроизвести так (команды удаляют данные тестовой базы):

```sh
kubectl -n lab3 scale deployment/postgres --replicas=0
kubectl -n lab3 wait --for=delete pod -l app=postgres --timeout=2m
kubectl -n lab3 scale deployment/postgres --replicas=1
kubectl -n lab3 rollout status deployment/postgres
kubectl -n lab3 get pods
```

До масштабирования в базе была 131 таблица, после возврата реплики их осталось 0. PostgreSQL снова стал готов, а под Nextcloud остался в состоянии `0/1 Running` с нулем перезапусков. У Service не осталось готовых адресов. Через уже открытый port-forward запрос к `/login` вернул HTTP 500.

Для удаления учебной установки выполните `kubectl delete namespace lab3`.
