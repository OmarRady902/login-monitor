# Measurements (fill one column per deployment)

Run each measurement three times and record the average. Write the units next to every number.

| Measure | How to measure |
|---|---|
| Time to start the service | VM: `time sudo systemctl restart login-monitor` then `curl` until 200. Containers: `time docker start db app`. Kubernetes: time from `kubectl apply` until both Pods are Ready. Hybrid: same as Kubernetes. |
| Disk space used | VM: `df -h /` before and after install, or `du -sh /opt/login-monitor /var/lib/postgresql`. Containers: `docker system df`, `docker images`. Kubernetes: `minikube ssh -- df -h`. |
| Memory used when idle | VM: `free -m`. Containers: `docker stats --no-stream`. Kubernetes: `kubectl top pods` (needs `minikube addons enable metrics-server`). |
| Behaviour when the application is stopped | VM: `sudo systemctl stop login-monitor`, note that it stays down until restarted. Containers: `docker stop app`. Kubernetes: `kubectl delete pod <name>` and note it is replaced. |
| Effort to run four copies of the application | Count the commands and steps. VM: many. Containers: four `docker run` with different ports. Kubernetes: `kubectl scale deployment login-monitor --replicas=4`. |

## Results (average of three runs, units next to every number)

| Measure | VM | Containers | Kubernetes | Hybrid |
|---|---|---|---|---|
| Time to start the service | 0.46 s (avg of 0.42 s, 0.46 s, 0.51 s) | 0.47 s (avg of 0.43 s, 0.47 s, 0.51 s) | | |
| Disk space used | 81 MB app + DB (`34M` `/opt/login-monitor`, `47M` `/var/lib/postgresql`) | 581.9 MB (`533.5 MB` images + `48.2 MB` `pgdata` volume; `144 MB` app, `468 MB` postgres) | | |
| Memory used when idle | 2330 MiB VM used (`free -m`; 3879 MiB total) | 42.27 MiB containers (`23.2 MiB` app + `19.07 MiB` db) | | |
| Behaviour when the application is stopped | Stays down until `systemctl start` (Nginx returns 502) | Stays down until `docker start app` (`curl` returns 000) | | |
| Effort to run four copies of the application | High (4 units/ports + Nginx upstream config) | Medium (4 `docker run` commands on different ports) | | |

## Conclusion (when each model fits)

Fill in after completing the measurements above:

- **Virtual Machine:** Best when ...
- **Containers:** Best when ...
- **Kubernetes:** Best when ...
- **Hybrid:** Best when ...

## Quick measurement commands for Stage 3 & Stage 4

Run each 3 times and record the average in the table above:

```bash
# Stage 3 start time
kubectl delete -f k8s/stage3/
time bash -c 'kubectl apply -f k8s/stage3/ && kubectl wait --for=condition=ready pod -l app=db --timeout=120s && kubectl wait --for=condition=ready pod -l app=login-monitor --timeout=120s'

# Stage 3 idle memory and disk
kubectl top pods
minikube ssh -- df -h /

# Stage 4 start time (after setting VM IP in k8s/stage4/app.yaml)
kubectl delete -f k8s/stage4/
time bash -c 'kubectl apply -f k8s/stage4/ && kubectl wait --for=condition=ready pod -l app=login-monitor --timeout=120s'
kubectl top pods
```
