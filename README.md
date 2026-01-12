**Kubernetes Observability & Reliability Project: OnCall + MySQL + SLA Monitoring**

Этот репозиторий представляет собой цельный практический проект по развёртыванию и эксплуатации сервиса в **Kubernetes** с упором на **SRE-подход**:

* развёртывание приложения **OnCall** и инфраструктурной зависимости **MySQL**;
* централизованный сбор **логов** в **Sage Observability**;
* сбор и доставка **метрик Prometheus** в **Sage** через **vmagent**;
* формализация и измерение **SLI / SLO / SLA**;
* реализация **probes** для активной проверки **доступности сервиса**;
* подсчёт **SLA** на основе данных **пробинга** (**sla-calculator**);
* построение эксплуатационного **Grafana Dashboard** (ресурсы, **probes**, **SLA**);
* практическая демонстрация **deployment strategies** (**Recreate / Rolling / Blue-Green / Canary**);
* настройка **Sticky Sessions** (affinity по **HTTP headers**) через **ingress-nginx**.

Проект моделирует рабочий **production-сценарий** эксплуатации сервиса: от **деплоя** и публикации — до **observability**, **SLO** и измеримого **SLA**.
