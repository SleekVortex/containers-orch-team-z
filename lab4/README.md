# ЛР 4. Трекер учебных дедлайнов в Kubernetes

Трекер принимает учебные задания по HTTP и хранит их в PostgreSQL. В Kubernetes у API и базы отдельные Deployment. Перед запуском API init-контейнер `migrate` создает таблицу дедлайнов.

## Запуск

Для запуска нужны Docker, k3d, kubectl и OpenSSL, для проверки API — Python 3 и curl. Из корня репозитория перейдите в папку `lab4`, создайте локальный кластер и загрузите в него образ, собранный из [Dockerfile трекера](Dockerfile). Перед созданием namespace проверьте, что текущий контекст — `k3d-deadlines-lab4`.

```sh
cd lab4
k3d cluster create deadlines-lab4 --api-port 127.0.0.1:6554 --no-lb
docker build -t deadlines-lab4:local .
k3d image import deadlines-lab4:local -c deadlines-lab4
kubectl config current-context
kubectl create namespace lab4
```

### Настройки трекера и базы

Каждый Deployment получает через `envFrom` свой [ConfigMap](config.yml) и свой Secret. [Kustomize](kustomization.yaml) создает два Secret из локальных файлов и добавляет к их именам хеш содержимого.

| Компонент | ConfigMap | Secret |
| --- | --- | --- |
| [API и миграция](api.yml) | `tracker-config` — `DB_HOST`, `DB_NAME` | `tracker-login` — `DB_USER`, `DB_PASSWORD` |
| [PostgreSQL](postgres.yml) | `postgres-config` — `POSTGRES_DB`, `PGDATA` | `postgres-login` — `POSTGRES_USER`, `POSTGRES_PASSWORD` |

Имя базы, логин и пароль совпадают у обоих компонентов. Команды ниже генерируют пароль один раз. Если у вас уже есть `postgres.env` с ключами `DB_USER` и `DB_PASSWORD`, команды перенесут его в `tracker.env` и создадут `postgres.env` с ключами PostgreSQL. Сохраните оба файла для повторных запусков. Git пропускает их по правилам в [.gitignore](.gitignore).

```sh
umask 077
if grep -qs '^DB_USER=' postgres.env; then
  mv -n postgres.env tracker.env
fi
if [ ! -e tracker.env ] && [ ! -e postgres.env ]; then
  printf 'DB_USER=tracker\nDB_PASSWORD=%s\n' "$(openssl rand -hex 24)" > tracker.env
fi
test -e postgres.env || sed 's/^DB_/POSTGRES_/' tracker.env > postgres.env
test -e tracker.env || sed 's/^POSTGRES_/DB_/' postgres.env > tracker.env

kubectl -n lab4 apply -k .
kubectl -n lab4 rollout status deployment/postgres --timeout=6m
kubectl -n lab4 rollout status deployment/api --timeout=6m
kubectl -n lab4 get pods,svc,pvc,configmap,secret -l app.kubernetes.io/part-of=deadline-tracker
```

PostgreSQL доступен через Service `postgres` на порту 5432. Переменная `PGDATA` указывает на каталог `/var/lib/postgresql/data/pgdata` внутри тома `pgdata`. Для тома нужен StorageClass по умолчанию, в k3d это `local-path`.

API и init-контейнер используют один локальный образ. Сначала `python -m app migrate` создает таблицу, если ее еще нет. Если база пока недоступна, Kubernetes повторяет запуск init-контейнера. После успешной миграции стартует `python -m app serve`. Liveness-проба обращается к `/health/live`, а readiness-проба на `/health/ready` проверяет чтение таблицы. Общая метка `app.kubernetes.io/part-of=deadline-tracker` задана в [kustomization.yaml](kustomization.yaml).

## Проверка

Проверяли в k3d 5.9.0 на Kubernetes 1.35.5. Оба пода перешли в состояние `1/1 Running`, PVC `pgdata` получил статус `Bound`, а init-контейнер `migrate` завершился с кодом 0.

![Состояние подов, сервисов, тома и завершенной миграции в namespace lab4](screenshots/kubernetes.png)

Откройте порт API и оставьте команду работать в терминале.

```sh
kubectl -n lab4 port-forward service/api 18084:8000
```

Во втором терминале откройте папку `lab4` и запустите [проверку API](check.py). Она добавляет два учебных задания, проверяет их сортировку по сроку и отмечает одно как сданное. Ответы сервиса также можно посмотреть в [Swagger UI](http://127.0.0.1:18084/docs).

```sh
python3 check.py http://127.0.0.1:18084
curl -fsS http://127.0.0.1:18084/deadlines
```

На тестовой базе запрос `GET /deadlines` вернул HTTP 200 и два задания по возрастанию срока сдачи. У задания с `id=1` значение `submitted` изменилось на `true`.

![Ответ трекера в Swagger UI с двумя заданиями и отметкой о сдаче](screenshots/deadlines.png)

## Что происходит при перезапуске базы

Оставив port-forward открытым, уменьшили число реплик PostgreSQL до нуля, а затем вернули одну.

```sh
kubectl -n lab4 scale deployment/postgres --replicas=0
kubectl -n lab4 wait --for=delete pod -l app=postgres --timeout=2m
kubectl -n lab4 wait --for=condition=Ready=false pod -l app=api --timeout=2m
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:18084/health/live
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:18084/health/ready
kubectl -n lab4 scale deployment/postgres --replicas=1
kubectl -n lab4 rollout status deployment/postgres --timeout=6m
kubectl -n lab4 wait --for=condition=Ready pod -l app=api --timeout=2m
curl -fsS http://127.0.0.1:18084/deadlines
```

Пока база была остановлена, `/health/live` возвращал 200, а `/health/ready` — 503. Kubernetes пометил под API как неготовый. Новый под PostgreSQL подключил тот же том. После восстановления готовности API вернул обе исходные записи с теми же идентификаторами и отметкой о сдаче.

Для удаления учебного кластера выполните `k3d cluster delete deadlines-lab4`. Вместе с кластером удалится том с тестовой базой.
